using System.Collections.Generic;
using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Construcciones del Jardín Último, colocadas según Art/JardinUltimo/PLANO-JARDIN.md: muro sur y arco,
    /// fuente, terraza de la Guardiana, las dos alcobas de estatuas, santuario de los cristales, mirador con
    /// su estanque e invernadero. Cada una con sus colisiones (cajas, rampas en las escaleras y prismas en las
    /// plataformas: ningún escalón pide saltar) y sus luces.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static readonly Vector3 JArch = new Vector3(-1.65f, 0f, -10.4f);
        static readonly Vector3 JTerrace = new Vector3(2.6f, 0f, 13.2f);
        const float JTerraceX = 6.1f, JTerraceZ = 4.8f, JTerraceHeight = 0.6f;
        static readonly Vector3 JTerraceStairs = new Vector3(1.8f, 0f, 7.24f);
        static readonly Vector3 JDeerAlcove = new Vector3(-8.2f, 0f, -5.3f);
        static readonly Vector3 JRabbitAlcove = new Vector3(7.8f, 0f, -5.8f);
        const float JAlcoveRadius = 2.3f, JAlcoveHeight = 0.36f;
        static readonly Vector3 JShrine = new Vector3(3.4f, 0f, -7.5f);
        static readonly Vector3 JGazebo = new Vector3(10.4f, 0f, 6.3f);
        static readonly Vector3 JPond = new Vector3(9.6f, 0f, 2f);
        static readonly Vector3 JGreenhouse = new Vector3(-6.4f, 0f, 3.1f);
        const float JGreenhouseYaw = -40f;

        // El muro sur muere en el borde de cada alcoba, que hace de esquina del jardín.
        static readonly Vector3 JWallWestEnd = new Vector3(-8.85f, 0f, -7.72f);
        static readonly Vector3 JWallEastEnd = new Vector3(6.94f, 0f, -8.15f);

        // Alturas de apoyo de las piezas del kit (catálogo del plano).
        const float JLanternPillar = 1.05f, JArchPillar = 1.5f, JWallPillar = 1.45f, JStairPillar = 1.15f;
        const float JFawnStand = 1.325f, JBasinWater = 0.38f;

        static readonly Color JLanternColor = new Color(1f, 0.6f, 0.36f);

        // ---------- Utilidades ----------

        static Light JardinLight(Transform parent, string name, Vector3 position, Color color, float intensity, float range)
        {
            var light = new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(parent, false);
            light.transform.localPosition = position;
            light.type = LightType.Point;
            light.color = color;
            light.intensity = intensity;
            light.range = range;
            light.shadows = LightShadows.None;
            return light;
        }

        /// <summary>Farol encendido sobre un pilar corto, con su colisión. <paramref name="ground"/> es el pie del pilar.</summary>
        static Transform JardinLantern(Transform parent, Vector3 ground, float yaw = 0f)
        {
            Transform lantern = Group("Farol sobre pilar", parent);
            lantern.localPosition = ground;
            lantern.localRotation = Quaternion.Euler(0f, yaw, 0f);
            JKit("Pilar_Farol", lantern, Vector3.zero);
            JKit("Farol", lantern, new Vector3(0f, JLanternPillar, 0f));
            JardinLight(lantern, "Luz", new Vector3(0f, JLanternPillar + 0.32f, 0f), JLanternColor, 1.3f, 4.5f);
            BuildHalo(lantern, "Halo", new Vector3(0f, JLanternPillar + 0.34f, 0f), 1.7f, new Color(0.8f, 0.5f, 0.2f, 1f));
            Blocker("Pilar (colisión)", lantern, new Vector3(0f, 0.9f, 0f), new Vector3(0.55f, 1.8f, 0.55f));
            jardinFootprints.Add((new Vector2(ground.x, ground.z), 0.45f));
            return lantern;
        }

        /// <summary>Giro (yaw) con el que el eje +x local de una pieza queda a lo largo de <paramref name="direction"/>.</summary>
        static float YawAlong(Vector3 direction) => Mathf.Atan2(-direction.z, direction.x) * Mathf.Rad2Deg;

        /// <summary>Giro con el que el frente (−z local) de una pieza mira hacia <paramref name="direction"/>.</summary>
        static float YawFacing(Vector3 direction) => Mathf.Atan2(-direction.x, -direction.z) * Mathf.Rad2Deg;

        /// <summary>Rampa invisible sobre una escalera: sube del pie a la cabeza sin escalones.</summary>
        static void RampCollider(Transform parent, string name, Vector3 foot, Vector3 top, float width)
        {
            Vector3 forward = (top - foot).normalized;
            Vector3 right = Vector3.Cross(Vector3.up, forward).normalized;
            Vector3 normal = Vector3.Cross(forward, right);
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.position = (foot + top) / 2f - normal * 0.1f;
            go.transform.rotation = Quaternion.LookRotation(forward, normal);
            go.AddComponent<BoxCollider>().size = new Vector3(width, 0.2f, Vector3.Distance(foot, top) + 0.1f);
        }

        /// <summary>Plataforma pisable redonda o elíptica: prisma convexo con la cara de arriba en <paramref name="height"/>.</summary>
        static void PrismCollider(Transform parent, string name, Vector3 center, float radiusX, float radiusZ, float height, int sides = 28)
        {
            var builder = new MeshBuilder();
            var top = new List<Vector3>();
            for (int i = 0; i < sides; i++)
            {
                // Sentido horario visto desde arriba.
                float a = -i * 2f * Mathf.PI / sides;
                top.Add(new Vector3(Mathf.Cos(a) * radiusX, height, Mathf.Sin(a) * radiusZ));
            }
            for (int i = 0; i < sides; i++)
            {
                Vector3 a = top[i], b = top[(i + 1) % sides];
                builder.Face(new Vector3(a.x, 0f, a.z), new Vector3(b.x, 0f, b.z), b, a);
                int k = builder.Vertices.Count;
                builder.Vertices.Add(new Vector3(0f, height, 0f)); builder.Vertices.Add(a); builder.Vertices.Add(b);
                for (int n = 0; n < 3; n++) builder.Normals.Add(Vector3.up);
                builder.Triangles.Add(k); builder.Triangles.Add(k + 1); builder.Triangles.Add(k + 2);
            }
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = center;
            var collider = go.AddComponent<MeshCollider>();
            collider.sharedMesh = builder.ToMesh(name);
            collider.convex = true;
        }

        static float PolylineLength(List<Vector3> line)
        {
            float total = 0f;
            for (int i = 1; i < line.Count; i++) total += Vector3.Distance(line[i - 1], line[i]);
            return total;
        }

        static Vector3 PolylinePoint(List<Vector3> line, float distance)
        {
            for (int i = 1; i < line.Count; i++)
            {
                float span = Vector3.Distance(line[i - 1], line[i]);
                if (distance <= span || i == line.Count - 1) return Vector3.Lerp(line[i - 1], line[i], span > 1e-5f ? Mathf.Clamp01(distance / span) : 0f);
                distance -= span;
            }
            return line[line.Count - 1];
        }

        /// <summary>
        /// Balaustrada a lo largo de una línea (puntos a la altura de su base): pilarillos a distancias
        /// iguales y un tramo entre cada dos, estirado lo justo para encajar. Con su colisión.
        /// </summary>
        static void BalustradeAlong(Transform parent, List<Vector3> line, bool firstPost = true, bool lastPost = true)
        {
            const float post = 0.34f, nominal = 1.5f;
            float total = PolylineLength(line);
            int count = Mathf.Max(1, Mathf.RoundToInt(total / (nominal + post)));
            float pitch = total / count;
            for (int i = 0; i <= count; i++)
            {
                Vector3 at = PolylinePoint(line, i * pitch);
                if ((i > 0 || firstPost) && (i < count || lastPost))
                {
                    Vector3 around = PolylinePoint(line, Mathf.Min(i * pitch + 0.2f, total)) - PolylinePoint(line, Mathf.Max(i * pitch - 0.2f, 0f));
                    JKit("Balaustrada_Pilar", parent, at, YawAlong(around));
                }
                if (i == count) break;
                Vector3 next = PolylinePoint(line, (i + 1) * pitch);
                Vector3 direction = next - at;
                GameObject span = JKit("Balaustrada_Tramo", parent, (at + next) / 2f, YawAlong(direction));
                span.transform.localScale = new Vector3((direction.magnitude - post) / nominal, 1f, 1f);
                var box = span.AddComponent<BoxCollider>();
                box.center = new Vector3(0f, 0.4f, 0f);
                box.size = new Vector3(direction.magnitude / span.transform.localScale.x, 0.8f, 0.3f);
            }
        }

        /// <summary>Arco de elipse como línea de puntos, de <paramref name="from"/> a <paramref name="to"/> grados (antihorario desde +x).</summary>
        static List<Vector3> EllipseArc(Vector3 center, float radiusX, float radiusZ, float y, float from, float to)
        {
            var line = new List<Vector3>();
            int steps = Mathf.Max(2, Mathf.CeilToInt(Mathf.Abs(to - from) / 3f));
            for (int i = 0; i <= steps; i++)
            {
                float a = Mathf.Lerp(from, to, (float)i / steps) * Mathf.Deg2Rad;
                line.Add(new Vector3(center.x + Mathf.Cos(a) * radiusX, y, center.z + Mathf.Sin(a) * radiusZ));
            }
            return line;
        }

        // ---------- Muro sur y arco ----------

        static void BuildJardinWall(Transform world)
        {
            Transform wall = Group("Muro sur", world);

            // Arco de entrada: se oculta si su parte alta tapa al gato recién entrado.
            Transform arch = Group("Arco de entrada", wall);
            arch.localPosition = JArch;
            arch.gameObject.AddComponent<IsoOccluder>();
            JKit("Arco_Entrada", arch, Vector3.zero);
            JKit("Arco_Entrada_Hojas", arch, Vector3.zero);
            foreach (int side in new[] { -1, 1 })
                Blocker("Columna (colisión)", arch, new Vector3(side * 1.35f, 1.4f, 0f), new Vector3(0.5f, 2.8f, 0.6f));
            Blocker("Dovelas (ocultación)", arch, new Vector3(0f, 3.1f, 0f), new Vector3(3.4f, 0.9f, 0.8f));
            jardinFootprints.Add((new Vector2(JArch.x - 1.35f, JArch.z), 0.5f));
            jardinFootprints.Add((new Vector2(JArch.x + 1.35f, JArch.z), 0.5f));

            // Pilares con farol a cada lado del arco.
            var left = new Vector3(JArch.x - 2.1f, 0f, JArch.z);
            var right = new Vector3(JArch.x + 2.1f, 0f, JArch.z);
            foreach (Vector3 at in new[] { left, right })
            {
                Transform pillar = Group("Pilar del arco", wall);
                pillar.localPosition = at;
                JKit("Pilar_Arco", pillar, Vector3.zero);
                JKit("Farol", pillar, new Vector3(0f, JArchPillar, 0f));
                JardinLight(pillar, "Luz", new Vector3(0f, JArchPillar + 0.32f, -0.1f), JLanternColor, 1.5f, 5f);
                Blocker("Pilar (colisión)", pillar, new Vector3(0f, 1.1f, 0f), new Vector3(0.8f, 2.2f, 0.8f));
                jardinFootprints.Add((new Vector2(at.x, at.z), 0.6f));
            }

            // El muro sale de cada pilar del arco y dobla hacia las alcobas: cierra el jardín por el sur.
            WallRun(wall, 0.4f, left, new Vector3(-6.5f, 0f, -10.35f), JWallWestEnd);
            WallRun(wall, 0.4f, right, new Vector3(3.2f, 0f, -10.35f), JWallEastEnd);

            // Estandartes en la cara sur.
            JKit("Estandarte", wall, new Vector3(-5.15f, 1.28f, -10.63f));
            JKit("Estandarte", wall, new Vector3(1.85f, 1.28f, -10.63f));
        }

        /// <summary>
        /// Muro con balaustrada entre pilares. El primer punto ya tiene su pilar (medio ancho
        /// <paramref name="firstHalf"/>); en los demás se pone un pilar del muro.
        /// </summary>
        static void WallRun(Transform parent, float firstHalf, params Vector3[] points)
        {
            const float nominal = 2.4f, pillarHalf = 0.35f;
            for (int i = 1; i < points.Length; i++)
            {
                Vector3 a = points[i - 1], b = points[i];
                Vector3 direction = (b - a).normalized;
                float yaw = YawAlong(direction);
                GameObject pillar = JKit("Muro_Pilar", parent, b, yaw);
                var pillarBox = pillar.AddComponent<BoxCollider>();
                pillarBox.center = new Vector3(0f, 0.9f, 0f);
                pillarBox.size = new Vector3(0.7f, 1.8f, 0.7f);
                jardinFootprints.Add((new Vector2(b.x, b.z), 0.5f));

                Vector3 from = a + direction * (i == 1 ? firstHalf : pillarHalf), to = b - direction * pillarHalf;
                float length = Vector3.Distance(from, to);
                // Tramos largos: dos piezas, para no estirar los balaustres.
                int pieces = length > 3.4f ? 2 : 1;
                for (int k = 0; k < pieces; k++)
                {
                    Vector3 center = Vector3.Lerp(from, to, (k + 0.5f) / pieces);
                    GameObject span = JKit("Muro_Tramo", parent, center, yaw);
                    span.transform.localScale = new Vector3(length / pieces / nominal, 1f, 1f);
                    var box = span.AddComponent<BoxCollider>();
                    box.center = new Vector3(0f, 0.9f, 0f);
                    box.size = new Vector3(nominal, 1.8f, 0.5f);
                }
            }
        }

        // ---------- Fuente ----------

        static void BuildJardinFountain(Transform world)
        {
            Transform fountain = Group("Fuente", world);
            JKit("Fuente", fountain, Vector3.zero);
            GameObject water = JKit("Fuente_Agua", fountain, Vector3.zero, shadows: false);
            if (water.TryGetComponent(out MeshRenderer waterRenderer)) waterRenderer.sharedMaterial = JardinPondMaterial();
            GameObject jets = JKit("Fuente_Chorros_Agua", fountain, Vector3.zero, shadows: false);
            if (jets.TryGetComponent(out MeshRenderer jetRenderer)) jetRenderer.sharedMaterial = JardinFallMaterial();
            // La enredadera se modeló para una taza de 1,7 de radio; la taza mide 1,2.
            JKit("Enredadera_Fuente", fountain, Vector3.zero);

            foreach (var (x, z, yaw) in new[] { (-1.55f, -0.95f, 20f), (1.5f, -1.05f, 200f), (-1.95f, 0.55f, 110f), (1.85f, 0.6f, 300f), (0.25f, -1.6f, 70f) })
                JKit("Nenufares", fountain, new Vector3(x, JBasinWater + 0.012f, z), yaw, 0.9f, shadows: false);

            // La cervatilla: eco de luz sobre la taza, con pétalos que giran a su alrededor.
            Transform fawn = Group("Cervatilla de la fuente", fountain);
            fawn.localPosition = new Vector3(0f, JFawnStand, 0f);
            GameObject fawnModel = JKit("Cervatilla", fawn, Vector3.zero, 0f, 1f, shadows: false);
            Light fawnLight = JardinLight(fawn, "Luz de la cervatilla", new Vector3(0f, 0.9f, -0.3f), new Color(1f, 0.74f, 0.4f), 2f, 6f);
            // El eco respira: sube y baja apenas y su luz late.
            AddHover(fawnModel, 0.035f, 5f, 0f, fawnLight, 0.18f);
            BuildFawnEffects(fawn);

            // Brocal ovalado: cajas alrededor; y el pedestal.
            for (int i = 0; i < 18; i++)
            {
                float a = i * 2f * Mathf.PI / 18f;
                var at = new Vector3(Mathf.Cos(a) * 2.62f, 0.5f, Mathf.Sin(a) * 2.08f);
                var tangent = new Vector3(-Mathf.Sin(a) * 2.62f, 0f, Mathf.Cos(a) * 2.08f);
                BoxCollider box = Blocker("Brocal (colisión)", fountain, at, new Vector3(1.05f, 1f, 0.5f));
                box.transform.localRotation = Quaternion.Euler(0f, YawAlong(tangent), 0f);
            }
            Blocker("Placa y peldaños (colisión)", fountain, new Vector3(0f, 0.3f, -2.6f), new Vector3(2.4f, 0.6f, 1f));
            var pedestal = new GameObject("Pedestal (colisión)").AddComponent<CapsuleCollider>();
            pedestal.transform.SetParent(fountain, false);
            pedestal.center = new Vector3(0f, 1.5f, 0f);
            pedestal.radius = 0.9f;
            pedestal.height = 3.4f;
            // Huella ovalada del estanque: tres círculos.
            jardinFootprints.Add((Vector2.zero, 2.45f));
            jardinFootprints.Add((new Vector2(-0.95f, 0f), 2.1f));
            jardinFootprints.Add((new Vector2(0.95f, 0f), 2.1f));

            // Bancos del parterre: los del norte miran a la fuente y los del sur hacia el paseo.
            foreach (var (x, z, facing) in new[]
            {
                (-3.15f, 3.15f, new Vector3(1f, 0f, -1f)), (3.15f, 3.15f, new Vector3(-1f, 0f, -1f)),
                (-3f, -2.9f, new Vector3(-1f, 0f, -1f)), (3f, -2.9f, new Vector3(1f, 0f, -1f)),
            })
                JardinBench(world, new Vector3(x, 0f, z), YawFacing(facing));
        }

        static void JardinBench(Transform parent, Vector3 position, float yaw, float scale = 1f)
        {
            GameObject bench = JKit("Banco", parent, position, yaw, scale);
            var box = bench.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, 0.45f, 0f);
            box.size = new Vector3(1.6f, 0.9f, 0.5f);
            jardinFootprints.Add((new Vector2(position.x, position.z), 0.9f * scale));
        }

        // ---------- Terraza de la Guardiana ----------

        static void BuildJardinTerrace(Transform world)
        {
            Transform terrace = Group("Terraza de la Guardiana", world);
            JKit("Terraza_Base", terrace, JTerrace);
            PrismCollider(terrace, "Terraza (colisión)", JTerrace, JTerraceX, JTerraceZ, JTerraceHeight, 40);
            jardinFootprints.Add((new Vector2(JTerrace.x, JTerrace.z + 0.3f), 5.2f));
            jardinFootprints.Add((new Vector2(JTerrace.x - 3.3f, JTerrace.z), 3.3f));
            jardinFootprints.Add((new Vector2(JTerrace.x + 3.3f, JTerrace.z), 3.3f));

            // Escalinata: cinco peldaños de 0,12 × 0,24; la rampa los salva.
            float top = JTerraceStairs.z + 1.2f;
            JKit("Escalera_Terraza", terrace, JTerraceStairs);
            RampCollider(terrace, "Escalinata (rampa)", JTerraceStairs + new Vector3(0f, 0f, -0.05f), new Vector3(JTerraceStairs.x, JTerraceHeight, top + 0.05f), 2.4f);
            foreach (int side in new[] { -1, 1 })
            {
                var cheek = new Vector3(JTerraceStairs.x + side * 1.42f, 0f, JTerraceStairs.z + 0.6f);
                Blocker("Zanca (colisión)", terrace, cheek + Vector3.up * 0.6f, new Vector3(0.45f, 1.2f, 1.3f));
                var pillar = new Vector3(JTerraceStairs.x + side * 1.4f, JStairPillar, JTerraceStairs.z + 1.06f);
                JKit("Farol", terrace, pillar);
                JardinLight(terrace, "Luz de la escalinata", pillar + new Vector3(0f, 0.32f, 0f), JLanternColor, 1.2f, 4.5f);
                Blocker("Pilar de la escalinata (colisión)", terrace, new Vector3(pillar.x, 1f, pillar.z), new Vector3(0.5f, 2f, 0.5f));
            }
            jardinFootprints.Add((new Vector2(JTerraceStairs.x, JTerraceStairs.z + 0.6f), 1.75f));

            // Balaustrada del borde, de un lado de la escalinata al otro por detrás.
            const float inset = 0.22f;
            float rx = JTerraceX - inset, rz = JTerraceZ - inset;
            float AngleAt(float x) => -Mathf.Acos(Mathf.Clamp((x - JTerrace.x) / rx, -1f, 1f)) * Mathf.Rad2Deg;
            float right = AngleAt(JTerraceStairs.x + 1.72f), leftEnd = AngleAt(JTerraceStairs.x - 1.72f);
            BalustradeAlong(terrace, EllipseArc(JTerrace, rx, rz, JTerraceHeight, right, leftEnd + 360f), firstPost: false, lastPost: false);

            // Las tres sujeciones: estelas abrazadas por raíces blancas.
            foreach (var (x, z, yaw) in new[] { (-1.2f, 13.9f, -14f), (5.4f, 12.3f, 12f), (2.8f, 17.1f, 0f) })
            {
                Transform stele = Group("Estela (sujeción)", terrace);
                stele.localPosition = new Vector3(x, JTerraceHeight, z);
                stele.localRotation = Quaternion.Euler(0f, yaw, 0f);
                JKit("Estela", stele, Vector3.zero);
                JKit("Estela_Raices", stele, Vector3.zero);
                Blocker("Estela (colisión)", stele, new Vector3(0f, 1f, 0f), new Vector3(1.3f, 2f, 0.9f));
                JardinLight(stele, "Resplandor de las raíces", new Vector3(0f, 0.7f, -0.8f), new Color(1f, 0.8f, 0.72f), 0.6f, 3f);
            }

            // La Guardiana del Crepúsculo, tumbada al fondo a la derecha.
            Transform guardian = Group("Guardiana del Crepúsculo", terrace);
            guardian.localPosition = new Vector3(6.6f, JTerraceHeight, 14.9f);
            guardian.localRotation = Quaternion.Euler(0f, 8f, 0f);
            JKit("Cierva_Guardiana", guardian, Vector3.zero);
            JKit("Cierva_Astas", guardian, Vector3.zero, shadows: false);
            Light antlerLight = JardinLight(guardian, "Luz de las astas", new Vector3(-0.3f, 2.45f, -0.3f), new Color(1f, 0.8f, 0.5f), 1.6f, 5.5f);
            AddHover(antlerLight.gameObject, 0f, 7f, 0.1f, antlerLight, 0.14f);
            var body = new GameObject("Guardiana (colisión)").AddComponent<CapsuleCollider>();
            body.transform.SetParent(guardian, false);
            body.direction = 0;
            body.center = new Vector3(0f, 0.8f, 0f);
            body.radius = 0.95f;
            body.height = 3.4f;

            // Farol del borde este.
            Transform lamp = JardinLantern(terrace, new Vector3(8.15f, JTerraceHeight, 11.9f));
            lamp.name = "Farol de la terraza";
        }

        // ---------- Alcobas de las estatuas ----------

        /// <param name="stairs">Hacia dónde baja la escalera desde el centro, en grados (antihorario desde +x).</param>
        static void BuildJardinAlcove(Transform world, string name, Vector3 center, float stairs, string statue, float statueYaw, string arch, Vector3[] lanterns, int seed)
        {
            Transform alcove = Group(name, world);
            alcove.localPosition = center;
            JKit("Alcoba_Base", alcove, Vector3.zero);
            PrismCollider(alcove, "Plataforma (colisión)", Vector3.zero, JAlcoveRadius, JAlcoveRadius, JAlcoveHeight);
            jardinFootprints.Add((new Vector2(center.x, center.z), JAlcoveRadius + 0.25f));

            // Escalera de tres peldaños hacia el jardín.
            float rad = stairs * Mathf.Deg2Rad;
            var outward = new Vector3(Mathf.Cos(rad), 0f, Mathf.Sin(rad));
            Vector3 foot = outward * (JAlcoveRadius + 0.52f);
            JKit("Escalera_Alcoba", alcove, foot, YawFacing(outward));
            RampCollider(alcove, "Escalera (rampa)", center + foot + outward * 0.05f, center + outward * (JAlcoveRadius - 0.15f) + Vector3.up * JAlcoveHeight, 1.5f);
            jardinFootprints.Add((new Vector2(center.x, center.z) + new Vector2(outward.x, outward.z) * (JAlcoveRadius + 0.3f), 1.05f));

            // Estatua sobre su pedestal, dentro de la jardinera, y el arco florido detrás.
            // En tres cuartos, mirando hacia el centro del jardín, como en el concepto.
            JKit(statue, alcove, new Vector3(0f, JAlcoveHeight + 0.5f, 0f), statueYaw);
            var planter = new GameObject("Jardinera y estatua (colisión)").AddComponent<CapsuleCollider>();
            planter.transform.SetParent(alcove, false);
            planter.center = new Vector3(0f, 1.2f, 0f);
            planter.radius = 1.12f;
            planter.height = 3.2f;
            JKit(arch, alcove, new Vector3(0f, JAlcoveHeight, 1.72f));
            foreach (int side in new[] { -1, 1 })
                Blocker("Pie del arco (colisión)", alcove, new Vector3(side * 1f, JAlcoveHeight + 0.6f, 1.72f), new Vector3(0.3f, 1.2f, 0.5f));

            // Balaustrada por todo el borde salvo la escalera y el arco.
            const float rim = JAlcoveRadius - 0.18f, gap = 36f, archHalf = 30f;
            float first = stairs + gap, last = stairs - gap + 360f;
            while (first > 90f - archHalf) { first -= 360f; last -= 360f; }
            // Dos tiradas: de la escalera al arco y del arco a la escalera.
            if (90f - archHalf - first > 20f)
                BalustradeAlong(alcove, EllipseArc(Vector3.zero, rim, rim, JAlcoveHeight, first, 90f - archHalf), firstPost: true, lastPost: true);
            if (last - (90f + archHalf) > 20f)
                BalustradeAlong(alcove, EllipseArc(Vector3.zero, rim, rim, JAlcoveHeight, 90f + archHalf, last), firstPost: true, lastPost: true);

            foreach (Vector3 lantern in lanterns) JardinLantern(world, lantern);

            // Flores de la jardinera, alrededor del pedestal.
            var random = new System.Random(seed);
            string[] flowers = { "Lupinos_Rosa", "Flores_Crema", "Lupinos_Magenta", "Flores_Crema", "Flores_Coral", "Lupinos_Rosa" };
            for (int i = 0; i < 9; i++)
            {
                float a = (i * 40f + (float)random.NextDouble() * 18f) * Mathf.Deg2Rad;
                float r = 0.72f + (float)random.NextDouble() * 0.22f;
                JKit(flowers[i % flowers.Length], alcove, new Vector3(Mathf.Cos(a) * r, JAlcoveHeight + 0.08f, Mathf.Sin(a) * r),
                    (float)random.NextDouble() * 360f, 0.75f + (float)random.NextDouble() * 0.2f, shadows: false);
            }
        }

        // ---------- Santuario de los cristales ----------

        static void BuildJardinShrine(Transform world)
        {
            Transform shrine = Group("Santuario de los cristales", world);
            shrine.localPosition = JShrine;
            JKit("Santuario_Base", shrine, Vector3.zero);
            JKit("Santuario_Raices", shrine, Vector3.zero);
            JKit("Santuario_Cristales", shrine, Vector3.zero, shadows: false);
            Light crystalLight = JardinLight(shrine, "Luz de los cristales", new Vector3(0f, 1.1f, -0.5f), new Color(1f, 0.74f, 0.34f), 2.2f, 5.5f);
            AddHover(crystalLight.gameObject, 0f, 3.2f, 0.3f, crystalLight, 0.22f);
            BuildSparkles(shrine, "Chispas del santuario", new Vector3(0f, 1.3f, 0f), 0.8f, 1.4f, 18, new Color(1f, 0.8f, 0.36f), 311);
            BuildHalo(shrine, "Halo", new Vector3(0f, 1.3f, 0f), 3f, new Color(0.56f, 0.36f, 0.13f, 1f));
            // Dos peldaños de 0,12: algo menos en la colisión, para que el gato los suba sin tropezar.
            PrismCollider(shrine, "Tarima baja (colisión)", Vector3.zero, 1.35f, 1.35f, 0.11f, 24);
            PrismCollider(shrine, "Tarima alta (colisión)", Vector3.zero, 1f, 1f, 0.22f, 24);
            var roots = new GameObject("Raíces (colisión)").AddComponent<CapsuleCollider>();
            roots.transform.SetParent(shrine, false);
            roots.center = new Vector3(0f, 1.2f, 0f);
            roots.radius = 0.62f;
            roots.height = 2.6f;
            jardinFootprints.Add((new Vector2(JShrine.x, JShrine.z), 1.55f));

            JardinBench(world, new Vector3(1.55f, 0f, -6.75f), YawFacing(new Vector3(1f, 0f, -0.25f)));
        }

        // ---------- Mirador y estanque ----------

        static void BuildJardinGazebo(Transform world)
        {
            Transform gazebo = Group("Mirador", world);
            gazebo.localPosition = JGazebo;
            gazebo.gameObject.AddComponent<IsoOccluder>();
            JKit("Mirador", gazebo, Vector3.zero);
            JKit("Mirador_Glicinas", gazebo, Vector3.zero);
            PrismCollider(gazebo, "Base baja (colisión)", Vector3.zero, 1.45f, 1.45f, 0.11f, 24);
            PrismCollider(gazebo, "Base alta (colisión)", Vector3.zero, 1.3f, 1.3f, 0.22f, 24);
            foreach (float angle in new[] { -128f, -52f, 0f, 52f, 128f, 180f })
            {
                float a = angle * Mathf.Deg2Rad;
                var column = new GameObject("Columna (colisión)").AddComponent<CapsuleCollider>();
                column.transform.SetParent(gazebo, false);
                column.center = new Vector3(Mathf.Cos(a) * 1.12f, 1.2f, Mathf.Sin(a) * 1.12f);
                column.radius = 0.11f;
                column.height = 2.4f;
            }
            // Murete bajo de detrás, de la columna este a la oeste por el norte.
            for (int i = 0; i < 6; i++)
            {
                float a = (15f + i * 30f) * Mathf.Deg2Rad;
                BoxCollider low = Blocker("Murete (colisión)", gazebo, new Vector3(Mathf.Cos(a) * 1.12f, 0.6f, Mathf.Sin(a) * 1.12f), new Vector3(0.62f, 0.8f, 0.24f));
                low.transform.localRotation = Quaternion.Euler(0f, YawAlong(new Vector3(-Mathf.Sin(a), 0f, Mathf.Cos(a))), 0f);
            }
            Blocker("Cúpula (ocultación)", gazebo, new Vector3(0f, 2.7f, 0f), new Vector3(2.5f, 1f, 2.5f));
            JardinBench(gazebo, new Vector3(0.1f, 0.24f, 0.45f), 14f, 0.8f);
            JardinLight(gazebo, "Luz del mirador", new Vector3(0f, 1.9f, 0f), new Color(1f, 0.74f, 0.66f), 0.8f, 4f);
            jardinFootprints.Add((new Vector2(JGazebo.x, JGazebo.z), 1.7f));

            // Losas de paso desde el paseo, con su cuerda a un lado.
            Transform stones = Group("Losas de paso", world);
            var steps = new[] { new Vector3(6.7f, 0f, 1.35f), new Vector3(7.24f, 0f, 2.13f), new Vector3(7.83f, 0f, 2.86f), new Vector3(8.48f, 0f, 3.57f), new Vector3(9.05f, 0f, 4.33f), new Vector3(9.5f, 0f, 5.05f) };
            string[] pieces = { "Losa_Paso_A", "Losa_Paso_B", "Losa_Paso_C" };
            for (int i = 0; i < steps.Length; i++)
            {
                JKit(pieces[i % pieces.Length], stones, steps[i] + Vector3.up * 0.01f, 35f + i * 47f, 1f, shadows: false);
                jardinFootprints.Add((new Vector2(steps[i].x, steps[i].z), 0.5f));
            }
            var posts = new[] { new Vector3(6.25f, 0f, 2.45f), new Vector3(7.05f, 0f, 3.4f), new Vector3(8.15f, 0f, 4.45f) };
            for (int i = 0; i < posts.Length; i++)
            {
                GameObject post = JKit("Poste_Cuerda", stones, posts[i]);
                var capsule = post.AddComponent<CapsuleCollider>();
                capsule.center = new Vector3(0f, 0.4f, 0f);
                capsule.radius = 0.09f;
                capsule.height = 0.8f;
                if (i == 0) continue;
                Vector3 direction = posts[i] - posts[i - 1];
                GameObject rope = JKit("Cuerda", stones, posts[i - 1] + Vector3.up * 0.49f, YawAlong(direction));
                rope.transform.localScale = new Vector3(direction.magnitude / 1.5f, 1f, 1f);
                BoxCollider box = Blocker("Cuerda (colisión)", stones, (posts[i] + posts[i - 1]) / 2f + Vector3.up * 0.4f, new Vector3(direction.magnitude, 0.8f, 0.1f));
                box.transform.localRotation = Quaternion.Euler(0f, YawAlong(direction), 0f);
            }
            JardinLantern(world, new Vector3(6.4f, 0f, 1.75f));

            // Estanque: lámina de agua ovalada entre rocas, con la cascada al noreste.
            Transform pond = Group("Estanque", world);
            pond.localPosition = JPond;
            var water = new MeshBuilder();
            const int sides = 40;
            for (int i = 0; i < sides; i++)
            {
                float a = -i * 2f * Mathf.PI / sides, b = -(i + 1) * 2f * Mathf.PI / sides;
                int k = water.Vertices.Count;
                water.Vertices.Add(Vector3.zero);
                water.Vertices.Add(new Vector3(Mathf.Cos(a) * 1.4f, 0f, Mathf.Sin(a) * 1.1f));
                water.Vertices.Add(new Vector3(Mathf.Cos(b) * 1.4f, 0f, Mathf.Sin(b) * 1.1f));
                for (int n = 0; n < 3; n++) water.Normals.Add(Vector3.up);
                water.Triangles.Add(k); water.Triangles.Add(k + 1); water.Triangles.Add(k + 2);
            }
            GameObject surface = JardinMeshObject("Agua del estanque", pond, water.ToMesh("Jardin_Estanque"), JardinPondMaterial());
            surface.transform.localPosition = new Vector3(0f, 0.045f, 0f);
            JKit("Nenufares", pond, new Vector3(-0.45f, 0.055f, -0.25f), 40f, 0.8f, shadows: false);
            JKit("Nenufares", pond, new Vector3(0.4f, 0.055f, 0.3f), 190f, 0.7f, shadows: false);
            Vector3 fallFacing = new Vector3(-0.62f, 0f, -0.78f);
            GameObject cascade = JKit("Cascada_Rocas", pond, new Vector3(1.05f, 0f, 1.05f), YawFacing(fallFacing));
            // Lámina de agua: corre por la repisa (y = 0,85) y cae por el labio, al frente de la pieza.
            var fall = new MeshBuilder();
            fall.Face(new Vector3(-0.3f, 0.865f, 0.25f), new Vector3(0.3f, 0.865f, 0.25f), new Vector3(0.31f, 0.865f, -0.27f), new Vector3(-0.29f, 0.865f, -0.27f));
            fall.Face(new Vector3(-0.29f, 0.865f, -0.27f), new Vector3(0.31f, 0.865f, -0.27f), new Vector3(0.34f, 0.02f, -0.35f), new Vector3(-0.32f, 0.02f, -0.35f));
            JardinMeshObject("Cascada", cascade.transform, fall.ToMesh("Jardin_Cascada"), JardinFallMaterial());
            // Rocas del borde, salvo por donde llegan las losas.
            var random = new System.Random(97);
            string[] rocks = { "Roca_Media_A", "Roca_Pequena", "Roca_Media_B", "Roca_Pequena" };
            for (int i = 0; i < 11; i++)
            {
                float a = (i * 33f + 200f) * Mathf.Deg2Rad;
                if (Mathf.Cos(a) > 0.2f && Mathf.Sin(a) > 0.2f) continue;
                var at = new Vector3(Mathf.Cos(a) * 1.55f, 0f, Mathf.Sin(a) * 1.25f);
                JKit(rocks[i % rocks.Length], pond, at, (float)random.NextDouble() * 360f, 0.55f + (float)random.NextDouble() * 0.35f);
            }
            var pondBlock = new GameObject("Estanque (colisión)").AddComponent<CapsuleCollider>();
            pondBlock.transform.SetParent(pond, false);
            pondBlock.center = new Vector3(0.25f, 0.8f, 0.25f);
            pondBlock.radius = 1.55f;
            pondBlock.height = 3.2f;
            jardinFootprints.Add((new Vector2(JPond.x + 0.25f, JPond.z + 0.25f), 2.1f));
        }

        // ---------- Invernadero ----------

        static void BuildJardinGreenhouse(Transform world)
        {
            Transform house = Group("Invernadero", world);
            house.SetLocalPositionAndRotation(JGreenhouse, Quaternion.Euler(0f, JGreenhouseYaw, 0f));
            house.gameObject.AddComponent<IsoOccluder>();
            JKit("Invernadero", house, Vector3.zero);
            JKit("Invernadero_Interior", house, Vector3.zero, shadows: false);
            GameObject glass = JKit("Invernadero_Cristal", house, Vector3.zero, shadows: false);
            if (glass.TryGetComponent(out MeshRenderer glassRenderer)) glassRenderer.sharedMaterial = JardinGlassMaterial();
            // El cristal flota y gira despacio.
            Transform crystal = Group("Cristal que flota", house);
            crystal.localPosition = JGreenhouseCrystal;
            GameObject crystalModel = JKit("Invernadero_Cristal_Grande", crystal, Vector3.zero, 25f, 1f, shadows: false);
            Set(crystalModel.AddComponent<ElBosque.Mission.Spinner>(), "degreesPerSecond", p => p.vector3Value = new Vector3(0f, 22f, 0f));
            AddHover(crystal.gameObject, 0.09f, 6f, 0.5f);
            JKit("Invernadero_Escalera", house, new Vector3(0f, 0f, -1.3f));
            JKit("Hiedra_Roja", house, new Vector3(-1.975f, 0f, -0.02f));
            // Otra mata de hiedra, más pequeña, a la izquierda de la puerta.
            JKit("Hiedra_Roja", house, new Vector3(-1.2f, 0.6f, -0.03f), 0f, 0.78f);

            // Luz cálida de dentro y la del cristal.
            JardinLight(house, "Luz del cristal", JGreenhouseCrystal, new Color(1f, 0.66f, 0.6f), 1.6f, 4.5f);
            JardinLight(house, "Luz interior (fondo)", new Vector3(0f, 2.5f, 5.2f), new Color(1f, 0.7f, 0.36f), 1.3f, 4.5f);
            JardinLight(house, "Luz interior (centro)", new Vector3(0f, 1.8f, 3.9f), new Color(1f, 0.7f, 0.36f), 1.3f, 4.5f);
            JardinLight(house, "Luz interior (fachada)", new Vector3(-1.2f, 1.8f, 1.5f), new Color(1f, 0.7f, 0.36f), 1.2f, 4f);
            foreach (int side in new[] { -1, 1 })
            {
                var at = new Vector3(side * 1.2f, 2.05f, -0.02f);
                JKit("Farol_Pared", house, at);
                JardinLight(house, "Luz de la puerta", at + new Vector3(0f, -0.42f, -0.45f), JLanternColor, 1.6f, 4f);
                // Macetas sobre los dados altos de la escalera.
                var pot = new Vector3(side * 1f, 0.87f, -0.21f);
                JKit("Maceta", house, pot);
                JKit("Planta_Maceta", house, pot + Vector3.up * 0.4f, side * 40f, 1f, shadows: false);
            }
            GameObject west = JKit("Farol_Pared", house, new Vector3(-1.98f, 2f, 5.29f), 90f);
            JardinLight(house, "Luz del costado", west.transform.localPosition + new Vector3(-0.4f, -0.1f, 0f), JLanternColor, 2.2f, 4.5f);

            Blocker("Invernadero (colisión)", house, new Vector3(0f, 2.2f, 3.35f), new Vector3(3.95f, 4.4f, 6.7f));
            Vector3 foot = house.TransformPoint(new Vector3(0f, 0f, -1.35f)), head = house.TransformPoint(new Vector3(0f, 0.6f, 0.02f));
            RampCollider(house, "Escalera (rampa)", foot, head, 1.6f);
            foreach (int side in new[] { -1, 1 })
                Blocker("Murete de la escalera (colisión)", house, new Vector3(side * 1f, 0.5f, -0.65f), new Vector3(0.4f, 1f, 1.3f));
            Vector3 center = house.TransformPoint(new Vector3(0f, 0f, 3.35f));
            jardinFootprints.Add((new Vector2(center.x, center.z), 3.3f));
            jardinFootprints.Add((new Vector2(JGreenhouse.x, JGreenhouse.z), 2.3f));
            Vector3 back = house.TransformPoint(new Vector3(0f, 0f, 5.6f));
            jardinFootprints.Add((new Vector2(back.x, back.z), 2.4f));
            Vector3 stairs = house.TransformPoint(new Vector3(0f, 0f, -0.7f));
            jardinFootprints.Add((new Vector2(stairs.x, stairs.z), 1.3f));
        }

        // Dónde flota el cristal grande, en coordenadas del invernadero.
        static readonly Vector3 JGreenhouseCrystal = new Vector3(0f, 2.6f, 2.05f);
    }
}
