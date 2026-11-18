using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Mobiliario, luces y efectos de la Aldea Sumergida: postes de farol con su luz y su halo, cajas y barriles
    /// del muelle, el toldo y la valla del refugio, el torno y las barandas de la compuerta, las colisiones de lo
    /// que estorba el paso, el caño del refugio y el humo de las chimeneas. Las piezas son del kit «madera»
    /// (Art/scripts/sumergida_madera.py); los puntos de encaje de los faroles salen de ese guion.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static readonly Color SLanternLight = new Color(1f, 0.62f, 0.3f);
        static readonly Color SLanternHalo = new Color(0.8f, 0.5f, 0.2f);

        // Anilla de cada farol en las coordenadas de su pieza (kit de madera) y lo que baja de la anilla al cristal.
        // (Valores del guion del kit de madera tras su repaso del 2026-11-18; cada farol tiene su propia caída al cristal.)
        static readonly Vector3 SPostLantern = new Vector3(0.78f, 1.86f, -0.07f), SStallLantern = new Vector3(-1.3f, 1.2f, -0.26f);
        static readonly Vector3 SBoatLantern = new Vector3(-1.12f, 1.63f, 0f), SAwningLantern = new Vector3(-1.76f, 1.26f, 1f);
        const float SPostDrop = 0.45f, SStallDrop = 0.35f, SBoatDrop = 0.42f, SAwningDrop = 0.38f;
        const float SLanternDrop = 0.42f;
        // Los faroles de pared del kit de hitos (relojero y compuerta) son más cortos: el cristal queda 0,26 bajo la anilla.
        const float SWallLanternDrop = 0.26f;

        // Edificios y muebles grandes ya colocados, por su nombre: para colgarles luces, humo y colisiones.
        static readonly Dictionary<string, Transform> sumergidaBuildings = new Dictionary<string, Transform>();

        /// <summary>Píxel de la pintura en el que cae un punto del mundo (lo contrario de SPx).</summary>
        static Vector2 SPixel(Vector3 p)
        {
            float d = p.z + SCamDistance;
            return new Vector2(SConceptWidth / 2f + SFocal * p.x / d, SHorizon + SFocal * (SCamHeight - p.y) / d);
        }

        /// <summary>
        /// Punto del borde de una pasarela junto al píxel dado, <paramref name="outside"/> metros por fuera.
        /// <paramref name="side"/> +1 es la izquierda de quien la recorre en el sentido del plano.
        /// </summary>
        static Vector3 SWalkEdge(string walkName, float px, float py, int side, float outside)
        {
            SumergidaWalk walk = sWalks.Find(w => w.Name == walkName);
            if (walk == null) return SPx(px, py);
            var pixel = new Vector2(px, py);
            int best = 0;
            for (int i = 1; i < walk.Samples.Count; i++)
                if ((SPixel(walk.Samples[i]) - pixel).sqrMagnitude < (SPixel(walk.Samples[best]) - pixel).sqrMagnitude) best = i;
            Vector3 t = SFlat(walk.Samples[Mathf.Min(best + 1, walk.Samples.Count - 1)] - walk.Samples[Mathf.Max(best - 1, 0)]);
            return walk.Samples[best] + new Vector3(-t.z, 0f, t.x) * (side * (walk.Width / 2f + outside));
        }

        /// <summary>Luz cálida y halo de un farol, dada su anilla en el mundo.</summary>
        // En la pintura cada farol alumbra su rincón, no la fachada entera: luces bajas y de poco alcance.
        static void SLantern(Transform parent, string name, Vector3 ring, float intensity = 1.1f, float range = 3.8f, float halo = 1.6f, float drop = SLanternDrop)
        {
            Vector3 glass = ring + Vector3.down * drop;
            JardinLight(parent, name, glass, SLanternLight, intensity, range);
            BuildHalo(parent, name + " (halo)", glass, halo, SLanternHalo);
        }

        /// <summary>Pieza que estorba el paso: lleva una caja de colisión de su tamaño, algo encogida.</summary>
        static GameObject SSolid(Transform parent, string piece, Vector3 position, float yaw, float scale = 1f, float shrink = 0.85f)
        {
            GameObject go = SKit(piece, parent, position, yaw, scale);
            if (!HasSumergidaPiece(piece)) return go;
            Bounds bounds = SumergidaBounds(piece);
            var box = go.AddComponent<BoxCollider>();
            box.center = bounds.center;
            box.size = new Vector3(bounds.size.x * shrink, bounds.size.y, bounds.size.z * shrink);
            return go;
        }

        static void BuildSumergidaProps(Transform world)
        {
            Transform props = Group("Mobiliario", world);
            Transform lights = Group("Luces", world);

            // ---- Postes de farol: dos en la llegada (pasarela del oeste y esquina del muelle) y dos junto a la escalera
            // del risco, donde los pinta el concepto. Quedan por fuera de las barandas: no estorban.
            if (HasSumergidaPiece("Poste_Farol"))
            {
                (string name, Vector3 at, float yaw)[] posts =
                {
                    ("Farol de la pasarela", SWalkEdge("Pasarela del oeste", 52f, 655f, 1, 0.14f), 0f),
                    ("Farol del muelle", SPx(364f, 812f, 0.78f), 0f),
                    ("Farol de la escalera", SWalkEdge("Escalera del risco", 1387f, 215f, 1, 0.5f), 20f),
                    ("Farol de la salida", SWalkEdge("Escalera del risco", 1502f, 50f, 1, 0.5f), 20f),
                };
                foreach (var (name, at, yaw) in posts)
                {
                    GameObject post = SKit("Poste_Farol", props, at, yaw);
                    SLantern(lights, name, post.transform.TransformPoint(SPostLantern), drop: SPostDrop);
                }
            }

            // ---- Estandartes granates de la escalera del risco: uno arriba, a la izquierda de los peldaños (píxeles
            // 1425–1455, filas 25–95), y otro abajo, en la peña de la derecha junto al techo de la compuerta (1445–1480,
            // 245–325).
            if (HasSumergidaPiece("Estandarte"))
            {
                SKit("Estandarte", props, SWalkEdge("Escalera del risco", 1465f, 110f, 1, 0.6f), 0f);
                SOnGround(props, "Estandarte", 12.85f, 0.12f, 0f, 1f, 0.05f);
            }

            // ---- Muelle: la pila de cajas, el barril y la nasa junto al farol, y las cajas del lado del puesto.
            const float quay = 0.78f;
            if (HasSumergidaPiece("Caja_A"))
            {
                GameObject crate = SSolid(props, "Caja_A", SPx(416f, 838f, quay), 12f, 1.15f);
                SKit("Caja_B", props, crate.transform.position + Vector3.up * SumergidaBounds("Caja_A").max.y * 1.15f, -22f);
                SSolid(props, "Barril", SPx(458f, 827f, quay), 40f);
                SSolid(props, "Nasa", SPx(487f, 826f, quay), 10f);
                SKit("Rollo_Cuerda", props, SPx(472f, 852f, quay), 65f);
                SSolid(props, "Caja_A", SPx(748f, 843f, quay), -8f);
                SSolid(props, "Caja_B", SPx(772f, 822f, quay), 25f);
            }

            // ---- Puesto del mercader y barca: farol de cada uno, y el mostrador como obstáculo.
            if (sumergidaBuildings.TryGetValue("Puesto del mercader", out Transform stall))
            {
                Blocker("Puesto (colisión)", stall, new Vector3(0f, 0.6f, 0.1f), new Vector3(3f, 1.2f, 1.7f));
                SLantern(lights, "Farol del puesto", stall.TransformPoint(SStallLantern), 1.3f, drop: SStallDrop);
            }
            if (sumergidaBuildings.TryGetValue("Barca", out Transform boat)) SLantern(lights, "Farol de la barca", boat.TransformPoint(SBoatLantern), 1f, 3.4f, drop: SBoatDrop);

            // ---- Refugio: toldo con su mesa, colisiones de la cabaña y del depósito, valla del huerto y barril.
            const float terrace = 2.3f;
            if (HasSumergidaPiece("Toldo_Refugio"))
            {
                GameObject awning = SKit("Toldo_Refugio", props, SPx(182f, 204f, terrace), -15f);
                Blocker("Mesa (colisión)", awning.transform, new Vector3(0f, 0.4f, 0f), new Vector3(1.6f, 0.8f, 0.9f));
                SLantern(lights, "Farol del toldo", awning.transform.TransformPoint(SAwningLantern), 1f, 3.4f, 1.4f, SAwningDrop);
            }
            if (sumergidaBuildings.TryGetValue("Cabaña del refugio", out Transform cabin))
            {
                Blocker("Cabaña (colisión)", cabin, new Vector3(-0.14f, 1.3f, -0.06f), new Vector3(2.7f, 2.6f, 2.5f));
                // Boca de la chimenea, dato del kit de casas (su pieza de humo no se usa: aquí el humo son bocanadas).
                Smoke(cabin, new Vector3(-0.655f, 2.6f, -0.3f));
            }
            if (sumergidaBuildings.TryGetValue("Depósito de agua", out Transform tank)) Blocker("Depósito (colisión)", tank, new Vector3(0f, 1.2f, 0f), new Vector3(1.5f, 2.4f, 1.4f));
            SumergidaArea garden = sAreas.Find(a => a.Name == "Huerto del refugio");
            if (garden != null && HasSumergidaPiece("Valla_Huerto"))
            {
                // Por el frente y por los dos costados; en el del oeste deja libre el pie de la escalera.
                float h = garden.Height;
                Vector3 southWest = SPx(255.3f, 327.1f, h), southEast = SPx(455f, 300f, h), northEast = SPx(455f, 251.5f, h), northWest = SPx(280.5f, 275.5f, h);
                SFence(props, southWest, southEast, 0f, 0f);
                SFence(props, southEast, northEast, 0f, 0f);
                SFence(props, southWest, northWest, 1.3f, 0f);
            }
            if (HasSumergidaPiece("Barril")) SOnGround(props, "Barril", -11.75f, 8.4f, 25f);

            // ---- Compuerta: el torno y las barandas de la plataforma (hacia el canal y por el frente de la izquierda).
            const float platform = 1.05f;
            // El torno, en el centro del entablado que le deja el kit de piedra.
            if (HasSumergidaPiece("Torno_Compuerta")) SSolid(props, "Torno_Compuerta", new Vector3(8.25f, platform, -4.88f), 30f);
            if (HasSumergidaPiece("Baranda_Madera"))
            {
                SFence(props, SPx(1262f, 641f, platform), SPx(1338f, 603f, platform), 0f, 0f, "Baranda_Madera");
                SFence(props, SPx(1170f, 639f, platform), SPx(1216f, 652f, platform), 0f, 0f, "Baranda_Madera");
            }

            // ---- Casas: luz en los dos faroles que el kit ya trae modelados (centro del cristal) y un halo cálido en cada
            // ventana encendida que da a algo pisable o al lago (centro de la ventana y hacia dónde mira; kit de casas).
            (string building, Vector3 glass)[] houseLanterns =
            {
                ("Casa central", new Vector3(0.42f, 1.97f, -1.9f)), ("Cabaña del refugio", new Vector3(-1.54f, 0.6f, 0.15f)),
            };
            foreach (var (building, glass) in houseLanterns)
                if (sumergidaBuildings.TryGetValue(building, out Transform house))
                    SLantern(lights, "Farol de " + building.ToLowerInvariant(), house.TransformPoint(glass) + Vector3.up * SLanternDrop, 1f, 3.2f, 1.4f);
            (string building, Vector3 center, Vector3 facing)[] windows =
            {
                ("Casa central", new Vector3(-1.22f, 1.99f, -0.29f), Vector3.left), ("Casa de la chimenea", new Vector3(0.45f, 0.43f, -1.15f), Vector3.back),
                ("Casa de la chimenea", new Vector3(-0.9f, 1.57f, -1.01f), Vector3.back), ("Casa del sur", new Vector3(1.8f, 0.38f, 0.04f), Vector3.right),
                ("Casa del este", new Vector3(0.7f, 0.47f, 0.07f), Vector3.right), ("Casa de piedra", new Vector3(-1.42f, 1.2f, -0.64f), Vector3.left),
                ("Casa de piedra", new Vector3(-1.42f, 0.19f, 0.58f), Vector3.left), ("Casa bajo el relojero B", new Vector3(0.97f, 1.37f, 0f), Vector3.right),
                ("Cabaña del refugio", new Vector3(0.12f, 0.72f, -0.92f), Vector3.back), ("Casa del norte", new Vector3(1.35f, 0.2f, -0.13f), Vector3.right),
                ("Casa del oeste B", new Vector3(1.12f, 0.42f, -0.03f), Vector3.right),
            };
            foreach (var (building, center, facing) in windows)
                if (sumergidaBuildings.TryGetValue(building, out Transform house))
                    BuildHalo(lights, "Ventana de " + building.ToLowerInvariant(), house.TransformPoint(center + facing * 0.12f), 1.1f, new Color(0.62f, 0.4f, 0.16f));

            // ---- Casa del relojero y compuerta: los dos faroles de cada puerta (anillas del kit de hitos), el humo de
            // la chimenea gorda y el agua que se escapa por debajo del portón.
            if (sumergidaBuildings.TryGetValue("Casa del relojero", out Transform clockmaker))
            {
                // Anillas de los faroles (R_FAROLES) y boca de la chimenea gorda (R_HUMO) del kit de hitos.
                SLantern(lights, "Farol del relojero (izquierda)", clockmaker.TransformPoint(new Vector3(0.73f, 3.12f, -0.9f)), 0.9f, 3f, 1.2f, SWallLanternDrop);
                SLantern(lights, "Farol del relojero (derecha)", clockmaker.TransformPoint(new Vector3(1.79f, 3.24f, -0.9f)), 0.9f, 3f, 1.2f, SWallLanternDrop);
                Smoke(clockmaker, new Vector3(0.855f, 5.73f, 0.35f), 0.5f);
            }
            if (sumergidaBuildings.TryGetValue("Compuerta", out Transform gate))
            {
                SLantern(lights, "Farol de la compuerta (izquierda)", gate.TransformPoint(new Vector3(-0.98f, 2.62f, -2.86f)), 1f, 3.4f, 1.6f, SWallLanternDrop);
                SLantern(lights, "Farol de la compuerta (derecha)", gate.TransformPoint(new Vector3(3.03f, 2.62f, -2.86f)), 1f, 3.4f, 1.6f, SWallLanternDrop);
                var spill = new MeshBuilder();
                Vector3 a = gate.TransformPoint(new Vector3(-0.55f, 0.34f, -1.32f)), b = gate.TransformPoint(new Vector3(1.95f, 0.34f, -1.32f));
                Vector3 c = gate.TransformPoint(new Vector3(2.05f, 0.02f, -1.62f)), d = gate.TransformPoint(new Vector3(-0.65f, 0.02f, -1.62f));
                spill.Face(d, c, b, a);
                GameObject foam = SumergidaMeshObject("Salto de la compuerta", props, spill.ToMesh("Sumergida_Salto"), SumergidaFallMaterial());
                foam.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            // ---- Caño del refugio: la tubería del depósito vierte en la pila del muro este de la terraza (kit de piedra:
            // centro (−6,45, 13,06), agua a 1,57) y la pila suelta el agua por su cara sur, boca en (−6,26, 1,12, 12,37);
            // cae al lago en (−6,20, 0, 12,13). En la pintura, el chorro nace en el píxel (478, 262).
            var basin = new MeshBuilder();
            basin.Face(new Vector3(-6.67f, 1.57f, 12.86f), new Vector3(-6.67f, 1.57f, 13.26f), new Vector3(-6.23f, 1.57f, 13.26f), new Vector3(-6.23f, 1.57f, 12.86f));
            SumergidaMeshObject("Agua de la pila", props, basin.ToMesh("Sumergida_Pila"), SumergidaWaterMaterial()).GetComponent<MeshRenderer>().shadowCastingMode =
                UnityEngine.Rendering.ShadowCastingMode.Off;
            var fall = new MeshBuilder();
            Vector3[] course = { new Vector3(-6.26f, 1.12f, 12.37f), new Vector3(-6.24f, 1.02f, 12.29f), new Vector3(-6.21f, 0.5f, 12.17f), new Vector3(-6.2f, 0.02f, 12.13f) };
            for (int i = 0; i < course.Length - 1; i++)
            {
                float a = 0.09f + i * 0.02f, b = 0.09f + (i + 1) * 0.02f;
                fall.Face(course[i + 1] + Vector3.left * b, course[i + 1] + Vector3.right * b, course[i] + Vector3.right * a, course[i] + Vector3.left * a);
            }
            GameObject spout = SumergidaMeshObject("Caño del refugio", props, fall.ToMesh("Sumergida_Cano"), SumergidaFallMaterial());
            spout.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        /// <summary>Agua que cae (el caño del refugio, el salto de la compuerta): blanca azulada, a la luz de la aldea.</summary>
        static Material SumergidaFallMaterial() => SumergidaSpecialMaterial("Agua que cae", "ElBosque/Estanque", m =>
        {
            m.SetColor("_RippleColor", new Color(0.6f, 0.86f, 0.9f));
            m.SetColor("_FoamColor", new Color(0.9f, 0.97f, 1f));
            m.SetFloat("_Fall", 1f);
            m.SetFloat("_Speed", 0.9f);
            m.SetFloat("_Scale", 1f);
            m.SetColor("_ShadeColor", new Color(0.55f, 0.7f, 0.74f));
            m.SetFloat("_LightAmount", 0.7f);
        });

        /// <summary>
        /// Tramos de valla (o de baranda) de <paramref name="from"/> a <paramref name="to"/>, dejando libres
        /// <paramref name="skipStart"/> y <paramref name="skipEnd"/> metros en las puntas. La pieza mide 2 m a lo
        /// largo de x, con el origen en el centro: se reparte en tramos iguales y se estira lo justo.
        /// </summary>
        static void SFence(Transform parent, Vector3 from, Vector3 to, float skipStart, float skipEnd, string piece = "Valla_Huerto")
        {
            Vector3 along = to - from;
            float length = along.magnitude - skipStart - skipEnd;
            if (length < 0.4f) return;
            along.Normalize();
            int count = Mathf.Max(1, Mathf.RoundToInt(length / 2f));
            float each = length / count;
            for (int i = 0; i < count; i++)
            {
                GameObject fence = SKit(piece, parent, from + along * (skipStart + each * (i + 0.5f)), SYawX(along));
                fence.transform.localScale = new Vector3(each / 2f, 1f, 1f);
            }
        }
    }
}
