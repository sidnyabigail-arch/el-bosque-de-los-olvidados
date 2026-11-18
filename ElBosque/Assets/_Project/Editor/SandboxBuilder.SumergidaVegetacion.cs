using System.Collections.Generic;
using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Lo verde y las peñas de la Aldea Sumergida, con las piezas del kit «naturaleza»
    /// (Art/scripts/sumergida_naturaleza.py): árboles frondosos y pinos sobre las orillas y los riscos, peñas
    /// al pie del agua, matas, lavanda y flores donde las pinta el concepto, nenúfares y el huerto del refugio.
    /// Todo va apoyado en el terreno de SandboxBuilder.SumergidaTerreno.cs.
    /// </summary>
    public static partial class SandboxBuilder
    {
        /// <summary>Caja de una pieza en sus propias coordenadas (para colisiones, apilar y repartir).</summary>
        static Bounds SumergidaBounds(string piece)
        {
            if (sumergidaPieces == null) LoadSumergidaPieces();
            return sumergidaPieces.TryGetValue(piece, out var found) ? found.mesh.bounds : new Bounds(Vector3.up * 0.5f, Vector3.one);
        }

        /// <summary>¿Cae el punto sobre algo pisable o a menos de <paramref name="margin"/> de ello?</summary>
        static bool SNearWalkable(float x, float z, float margin)
        {
            foreach (SumergidaWalk walk in sWalks)
                if (SRibbonDistance(walk, x, z, out _) < walk.Width / 2f + margin) return true;
            for (int k = 0; k < 9; k++)
            {
                float angle = k * Mathf.PI / 4f, r = k == 8 ? 0f : margin;
                var q = new Vector3(x + Mathf.Cos(angle) * r, 0f, z + Mathf.Sin(angle) * r);
                foreach (SumergidaArea area in sAreas)
                    if (SInside(area, q)) return true;
            }
            return false;
        }

        /// <summary>
        /// Árbol del kit plantado en el terreno. Con <paramref name="occluder"/>, se desvanece cuando tapa al gato:
        /// lleva una caja a la altura de la copa (no estorba el paso) para que la cámara lo detecte.
        /// </summary>
        static void STree(Transform parent, string piece, float x, float z, float yaw, float scale, bool occluder = false, float sink = 0.12f)
        {
            Transform tree = Group(piece, parent);
            tree.localPosition = new Vector3(x, SGround(x, z) - sink, z);
            SKit(piece, tree, Vector3.zero, yaw, scale);
            if (!occluder) return;
            tree.gameObject.AddComponent<IsoOccluder>();
            Bounds bounds = SumergidaBounds(piece);
            float bottom = Mathf.Max(2.4f, bounds.max.y * scale * 0.35f), top = bounds.max.y * scale;
            float width = Mathf.Max(bounds.size.x, bounds.size.z) * scale * 0.7f;
            var crown = new GameObject("Ocultación").AddComponent<BoxCollider>();
            crown.transform.SetParent(tree, false);
            crown.center = new Vector3(0f, (bottom + top) / 2f, 0f);
            crown.size = new Vector3(width, Mathf.Max(top - bottom, 0.5f), width);
        }

        /// <summary>
        /// Punto del terreno que la pintura dibuja en un píxel: donde el rayo de la cámara de la pintura toca primero
        /// la ribera o el risco. Sirve para plantar lo que crece en una ladera justo donde está pintado, sin suponer
        /// a qué altura queda. Falso si el rayo solo encuentra agua.
        /// </summary>
        static bool SPixelGround(float px, float py, out Vector3 point)
        {
            for (float h = 13f; h >= 0.2f; h -= 0.08f)
            {
                Vector3 p = SPx(px, py, h);
                if (SInLake(p.x, p.z) || SGround(p.x, p.z) < h - 0.04f) continue;
                point = new Vector3(p.x, h, p.z);
                return true;
            }
            point = Vector3.zero;
            return false;
        }

        /// <summary>Pieza suelta apoyada en el terreno (matas, flores, peñas).</summary>
        static GameObject SOnGround(Transform parent, string piece, float x, float z, float yaw, float scale = 1f, float sink = 0.03f) =>
            SKit(piece, parent, new Vector3(x, SGround(x, z) - sink, z), yaw, scale);

        static void BuildSumergidaVegetation(Transform world)
        {
            Transform green = Group("Vegetación", world);
            var random = new System.Random(2718);
            float R(float a, float b) => a + (float)random.NextDouble() * (b - a);

            // ---- Árboles frondosos: el grande de detrás de la cabaña, el del margen izquierdo y los de las riberas.
            Transform trees = Group("Árboles", green);
            Transform plants0 = Group("Matas de los riscos", green);
            // La copa del kit no es redonda: la A alcanza 5,9 m hacia −x y la B 4,9 hacia +x. En los dos del refugio ese
            // lado mira a la cámara (giro 270° y 90°), para que el follaje cuelgue sobre la cabaña y el margen izquierdo
            // como en la pintura; con otro giro solo se ven los troncos. Giro negativo = al azar.
            // El follaje del kit nace a 2,9–3,9 m del pie y la pintura lo enseña colgando sobre la cabaña y por todo el
            // margen izquierdo, encima de la senda. Para que entre en el encuadre, los del refugio van algo hundidos (el
            // pie queda detrás de la terraza) y los de la ribera, pegados a la senda, con la copa encima; estos se
            // desvanecen cuando tapan al gato.
            (float x, float z, float scale, string piece, float yaw, float sink, bool front)[] leafy =
            {
                (-9.6f, 17.4f, 1.15f, "Arbol_Frondoso_A", 270f, 1.2f, false), (-13.3f, 15.7f, 1f, "Arbol_Frondoso_A", 270f, 1.2f, false),
                (-15.7f, 11f, 0.95f, "Arbol_Frondoso_B", 90f, 0.8f, false), (-13.8f, 21.8f, 1.05f, "Arbol_Frondoso_B", -1f, 0.12f, false),
                // Los de la ribera abren la copa hacia el este (giro 0 la B, 180 la A), sobre la senda y hasta el agua.
                (-16.7f, 5.2f, 0.95f, "Arbol_Frondoso_B", 0f, 0.3f, true), (-17f, -0.4f, 0.9f, "Arbol_Frondoso_A", 180f, 0.3f, true),
                (-17f, -6.6f, 0.9f, "Arbol_Frondoso_B", 0f, 0.3f, true), (-18.6f, -11.5f, 0.9f, "Arbol_Frondoso_A", -1f, 0.12f, false),
                (-4.6f, 29f, 1f, "Arbol_Frondoso_A", -1f, 0.12f, false),
                (18f, -8.2f, 0.7f, "Arbol_Frondoso_A", -1f, 0.12f, false), (19f, 15f, 1f, "Arbol_Frondoso_B", -1f, 0.12f, false),
                (-22f, 17f, 1.05f, "Arbol_Frondoso_A", -1f, 0.12f, false), (-23f, -6f, 1f, "Arbol_Frondoso_B", -1f, 0.12f, false),
            };
            var planted = new List<Vector2>();
            foreach (var (x, z, scale, piece, yaw, sink, front) in leafy)
            {
                STree(trees, piece, x, z, yaw < 0f ? R(0f, 360f) : yaw, scale, front, sink);
                planted.Add(new Vector2(x, z));
            }

            // ---- Pinos: sobre los riscos del norte y del este, en la ribera y en las peñas de abajo.
            (float x, float z, string piece, bool front)[] pines =
            {
                (-5.5f, 25.8f, "Pino_C", false), (-1.5f, 27f, "Pino_C", false), (2f, 25.6f, "Pino_B", false), (4.6f, 24.2f, "Pino_C", false),
                (6.6f, 21.2f, "Pino_B", false), (7.2f, 17f, "Pino_C", false), (8.6f, 14.2f, "Pino_B", false), (0.5f, 30f, "Pino_C", false),
                (12.6f, 12.6f, "Pino_C", false), (14.2f, 10.2f, "Pino_B", false), (15.8f, 12.8f, "Pino_C", false), (17.2f, 8f, "Pino_C", false),
                (17.8f, 3.5f, "Pino_B", false), (16.6f, -0.5f, "Pino_C", false), (17.5f, -4.5f, "Pino_B", false), (13.2f, 8.4f, "Pino_A", false),
                (20f, 11f, "Pino_C", false), (21f, 2f, "Pino_C", false), (19.5f, -8f, "Pino_C", false),
                (-17.6f, 15f, "Pino_C", false), (-15.3f, 9.4f, "Pino_B", false), (-20.2f, 1.5f, "Pino_B", false), (-19.6f, -6.5f, "Pino_C", false),
                (-21.5f, 12.5f, "Pino_C", false), (-22f, -13f, "Pino_C", false),
                // Los de abajo quedan entre la cámara y el muelle: se desvanecen si tapan al gato.
                // Los pintados ahí son pequeños (su punta queda a unos 4 m sobre el agua).
                (9.7f, -20.3f, "Pino_B", true), (10.9f, -18.1f, "Pino_A", true), (13.4f, -16.4f, "Pino_A", true), (15.3f, -13.2f, "Pino_B", true),
                (16.4f, -10.2f, "Pino_B", false), (-12.2f, -18f, "Pino_A", true), (-16.2f, -15.6f, "Pino_B", true),
            };
            foreach (var (x, z, piece, front) in pines)
            {
                STree(trees, piece, x, z, R(0f, 360f), R(0.92f, 1.12f), front);
                planted.Add(new Vector2(x, z));
            }

            // ---- Arbolado del fondo: pinos y algún frondoso tierra adentro, para que lo alto de riscos y riberas no
            // sea un llano pelado. A más de 4,5 m del agua, en lo que no es cara de roca.
            Transform forest = Group("Arbolado del fondo", green);
            string[] conifers = { "Pino_A", "Pino_B", "Pino_B", "Pino_C", "Pino_C" };
            // Solo hasta donde alcanza la cámara de juego desde lo pisable (unos 12 m más allá): el resto no se ve nunca
            // y cada pino son 2000 triángulos.
            for (float gz = -24f; gz < 32f; gz += 3.7f)
                for (float gx = -30f; gx < 31f; gx += 3.7f)
                {
                    float x = gx + R(-2.1f, 2.1f), z = gz + R(-2.1f, 2.1f), dice = R(0f, 1f);
                    // Claros: el bosque no es una plantación. Delante de la aldea, casi nada y bajo.
                    bool clearing = Mathf.PerlinNoise(x * 0.09f + 40.2f, z * 0.09f + 17.3f) < 0.36f;
                    if (dice < (z < -11f ? 0.6f : 0.18f) || clearing || SInLake(x, z) || SShoreDistance(x, z, out _, out _) < 4.5f || SNearWalkable(x, z, 2.5f)) continue;
                    float h = SGround(x, z);
                    if (Mathf.Abs(SGround(x + 0.7f, z) - h) > 0.7f || Mathf.Abs(SGround(x, z + 0.7f) - h) > 0.7f) continue;
                    var p = new Vector2(x, z);
                    if (planted.Exists(q => (q - p).sqrMagnitude < 9f)) continue;
                    planted.Add(p);
                    // Al sur de lo pisable, lo alto se desvanece si tapa al gato.
                    bool front = z < -12f && Mathf.Abs(x) < 22f;
                    if (z < -11f) STree(forest, random.Next(2) == 0 ? "Pino_A" : "Pino_B", x, z, R(0f, 360f), R(0.8f, 1f), front);
                    // Un frondoso abre 5 m de copa: lejos de lo pisable, que no lo cubra.
                    else if (dice > 0.92f && !SNearWalkable(x, z, 7f)) STree(forest, dice > 0.96f ? "Arbol_Frondoso_A" : "Arbol_Frondoso_B", x, z, R(0f, 360f), R(0.6f, 0.85f), front);
                    else STree(forest, conifers[random.Next(conifers.Length)], x, z, R(0f, 360f), R(0.85f, 1.45f), front);
                    // Sotobosque al pie.
                    if (R(0f, 1f) < 0.5f) SOnGround(forest, random.Next(2) == 0 ? "Arbusto_Verde_A" : "Arbusto_Verde_B", x + R(-1.8f, 1.8f), z + R(-1.8f, 1.8f), R(0f, 360f), R(0.9f, 1.5f));
                }

            // ---- Lo que crece en los riscos, por el píxel de su pie en la pintura: los pinos de lo alto, el árbol de
            // junto a la casa del relojero, las matas de la escalera y los árboles del borde derecho.
            (float px, float py, string piece, float scale)[] painted =
            {
                (1250f, 168f, "Pino_C", 1.05f), (1395f, 92f, "Pino_C", 0.95f), (1186f, 104f, "Pino_C", 1f), (1516f, 336f, "Pino_B", 1.1f),
                (880f, 104f, "Pino_C", 1.05f), (1010f, 160f, "Pino_C", 1.1f), (960f, 96f, "Pino_B", 1f), (1330f, 60f, "Pino_B", 1f),
                (1216f, 258f, "Arbol_Frondoso_B", 0.42f), (1505f, 610f, "Arbol_Frondoso_A", 0.42f),
                (1302f, 300f, "Arbusto_Verde_A", 1.5f), (1262f, 420f, "Arbusto_Verde_B", 1.4f), (1436f, 250f, "Arbusto_Verde_A", 1.3f),
                (1300f, 190f, "Lavanda", 1.1f), (1312f, 184f, "Lavanda", 0.95f), (1398f, 142f, "Lavanda", 1.05f), (1408f, 150f, "Lavanda", 0.9f),
                (1480f, 300f, "Arbusto_Verde_B", 1.3f), (1345f, 240f, "Flores_Blancas", 1.2f),
            };
            foreach (var (px, py, piece, scale) in painted)
            {
                bool tree = piece.StartsWith("Pino") || piece.StartsWith("Arbol");
                if (!SPixelGround(px, py, out Vector3 at) || SNearWalkable(at.x, at.z, tree ? 1.1f : 0.25f)) continue;
                // Los frondosos de ladera van hundidos: el pie ancho del tronco no cabe en una repisa.
                if (tree) STree(trees, piece, at.x, at.z, R(0f, 360f), scale, false, piece.StartsWith("Arbol") ? 1.3f * scale / 0.42f * 0.42f : 0.15f);
                else SOnGround(plants0, piece, at.x, at.z, R(0f, 360f), scale);
                planted.Add(new Vector2(at.x, at.z));
            }

            // ---- Peñas: riscos del kit adosados a los tramos de risco, y rocas con musgo al pie del agua en lo demás.
            Transform rocks = Group("Peñas", green);
            string[] cliffs = { "Risco_A", "Risco_B", "Risco_C" }, stones = { "Roca_Orilla_A", "Roca_Orilla_B", "Roca_Orilla_C" };
            int points = SShore.Length / 4;
            float untilCliff = 2f, untilStone = 0.6f;
            for (int i = 0; i < points - 1; i++)
            {
                var a = new Vector2(SShore[4 * i], SShore[4 * i + 1]);
                var b = new Vector2(SShore[4 * i + 4], SShore[4 * i + 5]);
                float length = Vector2.Distance(a, b);
                if (length < 0.05f) continue;
                Vector2 along = (b - a) / length;
                // Tierra adentro queda a la izquierda de quien recorre la orilla en este sentido.
                var inland = new Vector2(-along.y, along.x);
                for (float s = 0f; s < length; s += 0.4f)
                {
                    Vector2 p = a + along * s;
                    float top = Mathf.Lerp(SShore[4 * i + 2], SShore[4 * i + 6], s / length);
                    if (p.y < -22f) continue;
                    untilCliff -= 0.4f;
                    untilStone -= 0.4f;
                    if (top > 5f && untilCliff <= 0f)
                    {
                        Vector2 q = p + inland * R(2.6f, 3.4f);
                        if (!SNearWalkable(q.x, q.y, 5.5f))
                        {
                            // El frente de la pieza (−z) mira al lago.
                            float yaw = Mathf.Atan2(inland.x, inland.y) * Mathf.Rad2Deg + R(-14f, 14f);
                            SKit(cliffs[random.Next(cliffs.Length)], rocks, new Vector3(q.x, -0.2f, q.y), yaw, R(0.7f, 0.95f) * Mathf.Clamp(top / 10f, 0.6f, 1f));
                            untilCliff = R(5.5f, 7.5f);
                        }
                    }
                    else if (top <= 5f && untilStone <= 0f)
                    {
                        Vector2 q = p + inland * R(0.1f, 0.5f);
                        if (!SNearWalkable(q.x, q.y, 1.3f))
                        {
                            SKit(stones[random.Next(stones.Length)], rocks, new Vector3(q.x, R(-0.35f, -0.05f), q.y), R(0f, 360f), R(0.75f, 1.2f));
                            untilStone = R(1.6f, 3f);
                        }
                    }
                }
            }

            // ---- Peñascos sobre las caras del risco que el agua no toca: la malla del terreno es lisa a trozos grandes y la
            // pintura enseña ahí bloques de roca gris con musgo. Peñas del kit hundidas en la ladera, nunca sobre lo
            // pisable ni delante de ello desde la cámara (que mira al norte y hacia abajo, 35°: algo de altura h tapa
            // lo que queda hasta 1,43·h más al norte).
            Transform boulders = Group("Peñascos del risco", green);
            for (float gz = -7f; gz < 30f; gz += 1.9f)
                for (float gx = -9f; gx < 28f; gx += 1.9f)
                {
                    float x = gx + R(-0.7f, 0.7f), z = gz + R(-0.7f, 0.7f);
                    if (SInLake(x, z) || SShoreDistance(x, z, out float top, out _) > 16f || top < 5f) continue;
                    float h = SGround(x, z);
                    float steep = Mathf.Max(Mathf.Abs(SGround(x + 0.8f, z) - h), Mathf.Abs(SGround(x, z + 0.8f) - h)) / 0.8f;
                    // En las caras empinadas, casi siempre; en lo llano de arriba, a corros (afloramientos entre la hierba).
                    bool outcrop = steep < 0.45f;
                    if (h < 1.2f || R(0f, 1f) < (outcrop ? (Mathf.PerlinNoise(x * 0.2f + 3f, z * 0.2f + 8f) > 0.55f ? 0.55f : 0.95f) : 0.25f)) continue;
                    string piece = stones[random.Next(stones.Length)];
                    float scale = outcrop ? R(1.3f, 2.3f) : R(1f, 1.8f);
                    float tall = SumergidaBounds(piece).max.y * scale;
                    if (SNearWalkable(x, z, 1.3f)) continue;
                    bool hides = false;
                    for (float k = 0f; k <= tall * 1.43f + 1f && !hides; k += 0.5f) hides = SNearWalkable(x, z + k, 0.6f);
                    if (hides) continue;
                    var p = new Vector2(x, z);
                    if (planted.Exists(q => (q - p).sqrMagnitude < 2.2f)) continue;
                    SKit(piece, boulders, new Vector3(x, h - 0.35f * tall, z), R(0f, 360f), scale);
                }

            // ---- Matas, lavanda y flores, donde las pinta el concepto.
            Transform plants = Group("Matas y flores", green);
            (float x, float z)[] bushes =
            {
                (-16.8f, -9.5f), (-16.6f, -1f), (-16f, 2.6f), (-14.9f, 8.2f), (-14.7f, 10.4f), (-10.5f, -16.4f), (8.4f, -16.8f), (12.8f, -13.6f),
                (14.2f, -7.4f), (12f, 9.4f), (7f, 16.2f), (-8.6f, 19.2f), (-16.4f, 13.6f), (-17.2f, -13.4f), (11.6f, -15.4f), (16f, -5.5f),
            };
            foreach (var (x, z) in bushes)
                if (!SNearWalkable(x, z, 0.7f)) SOnGround(plants, random.Next(2) == 0 ? "Arbusto_Verde_A" : "Arbusto_Verde_B", x, z, R(0f, 360f), R(0.9f, 1.25f));
            (float x, float z, int count)[] lavender =
            {
                (-12f, -15.3f, 3), (-10.7f, -16.1f, 2), (-13.7f, -15f, 2), (-14.3f, 9.4f, 3), (-14.8f, 8.5f, 2), (10.7f, 3f, 2), (12.9f, 1.2f, 2),
                (13.6f, 3.6f, 2), (-15.9f, -6.5f, 2), (11.9f, 6.4f, 2),
            };
            foreach (var (x, z, count) in lavender)
                for (int k = 0; k < count; k++)
                {
                    float px = x + R(-0.45f, 0.45f), pz = z + R(-0.45f, 0.45f);
                    if (!SNearWalkable(px, pz, 0.15f)) SOnGround(plants, "Lavanda", px, pz, R(0f, 360f), R(0.85f, 1.15f));
                }
            // La del techo de la compuerta, en su punta derecha (píxeles 1400–1480, filas 330–390), a la altura del rellano.
            foreach (var (px, py) in new[] { (1432f, 352f), (1452f, 366f), (1470f, 350f), (1418f, 372f) })
                SKit("Lavanda", plants, SPx(px, py, 4.3f), R(0f, 360f), R(0.9f, 1.15f));
            (float x, float z)[] flowers = { (-13.3f, 8.6f), (-13f, 9.3f), (-13.8f, 9f), (-9.7f, -16.5f), (-10.3f, -17f), (-12.9f, -16f), (-15.6f, 3.4f) };
            foreach (var (x, z) in flowers) SOnGround(plants, "Flores_Blancas", x, z, R(0f, 360f), R(0.9f, 1.3f));

            // ---- Nenúfares, por el píxel de la pintura.
            (float px, float py)[] lilies = { (265f, 675f), (1085f, 625f), (455f, 650f), (1080f, 738f), (1355f, 820f), (330f, 652f), (1105f, 640f), (240f, 690f) };
            foreach (var (px, py) in lilies) SKit("Nenufares_Aldea", plants, SPx(px, py, 0.02f), R(0f, 360f), R(0.9f, 1.3f), shadows: false);

            // ---- Huerto del refugio: hileras de coles y tomateras con tutor, dentro de la valla.
            SumergidaArea garden = sAreas.Find(a => a.Name == "Huerto del refugio");
            if (garden != null)
            {
                Transform bed = Group("Huerto", green);
                // Las hileras van paralelas al muro del frente: de la esquina suroeste del huerto a la sureste.
                Vector3 corner = SPx(255.3f, 327.1f, garden.Height);
                Vector3 south = (SPx(455f, 300f, garden.Height) - corner).normalized;
                Vector3 north = new Vector3(-south.z, 0f, south.x);
                float yaw = Mathf.Atan2(-south.z, south.x) * Mathf.Rad2Deg;
                for (int row = 0; row < 3; row++)
                    for (int k = 0; k < 2; k++)
                    {
                        Vector3 p = corner + south * (1.1f + k * 1.7f) + north * (0.6f + row * 0.72f);
                        if (SInside(garden, p)) SKit("Coles", bed, p, yaw + R(-4f, 4f), R(0.95f, 1.1f));
                    }
                for (int k = 0; k < 4; k++)
                {
                    Vector3 p = corner + south * (3.05f + (k % 2) * 0.7f) + north * (1.2f + (k / 2) * 0.85f);
                    if (SInside(garden, p)) SKit("Tomatera", bed, p, R(0f, 360f), R(1.05f, 1.25f));
                }
            }
        }
    }
}
