using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// El bosque que cierra el Corazón Blanco (§4.9), con las piezas del kit «vegetación» (copas de 5,2 a 10 m y de 5,7 a 7,9 m
    /// de alto, medidas en la pintura):
    ///   1. los cuatro árboles grandes pintados, por su píxel;
    ///   2. la primera fila: Arbol_Bosque_A/B/C a lo largo del límite, por fuera, cada 4–5 m;
    ///   3. el segundo anillo: Arbol_Bosque y Arbol_Fondo mezclados, hasta unos 10 m del límite;
    ///   4. el fondo: Arbol_Fondo_A/B hasta 22 m del límite y en todo lo que enseña la pintura (sus esquinas de arriba están a más
    ///      de 30 m), sin sombras lejos;
    ///   5. matas y rocas con musgo por el suelo del bosque, para que a pie no se vea hierba lisa entre los troncos.
    /// Cada árbol gira al azar (de semilla): ninguno se repite con el mismo giro. Ninguna copa tapa algo que se recorre, ni con la
    /// cámara de la pintura (la pintura lo deja todo abierto) ni con la cámara de juego (ortográfica, mira al norte y 35° hacia
    /// abajo); ninguna entra en la copa del Corazón Blanco. La colisión de cada árbol es su tronco (cápsula del kit) y los de la
    /// primera fila se desvanecen con la caja de su copa. El límite de lo que se recorre son muros invisibles por los lados de
    /// <see cref="CLimite"/>.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const float CIsoElevacion = 35f;

        /// <summary>
        /// ¿Taparía una copa, vista con la cámara de la pintura, algo que se recorre detrás de ella? Se miran 7 × 7 píxeles
        /// del rectángulo que ocupa la copa en la pintura; cada uno se lleva al suelo y, si cae dentro del límite y por detrás
        /// de la copa, la copa lo tapa. La pintura deja abierto todo lo que se recorre (salvo sus árboles grandes, que van aparte).
        /// </summary>
        static bool CHidesWalkable(Vector3 crownCenter, float radius, float halfHeight)
        {
            float scale = CFocal / (crownCenter.z - CCamZ);
            Vector2 c = CPixel(crownCenter);
            float pyTop = CPixel(crownCenter + Vector3.up * halfHeight).y, pyBottom = CPixel(crownCenter + Vector3.down * halfHeight).y;
            for (int i = 0; i <= 6; i++)
                for (int j = 0; j <= 6; j++)
                {
                    float px = c.x + Mathf.Lerp(-radius, radius, i / 6f) * scale, py = Mathf.Lerp(pyTop, pyBottom, j / 6f);
                    if (px < 0f || px > CConceptWidth || py < 0f || py > CConceptHeight) continue;
                    Vector3 g = CPx(px, py, CFuera);
                    if (g.z > crownCenter.z + 0.5f && CInsideLimit(g.x, g.z)) return true;
                    // Ni el agua del arroyo (SandboxBuilder.CorazonArroyo.cs): en la pintura ninguna copa la tapa.
                    if (CArroyoTapado(px, py, crownCenter.z)) return true;
                }
            return false;
        }

        /// <summary>
        /// ¿Taparía la copa algo que se recorre visto con la cámara de juego? Esa cámara es ortográfica, mira al norte y 35° hacia
        /// abajo: el rayo que pasa por un punto de la copa sigue hacia el norte 1,43 m por cada metro que baja. Se lanzan rayos
        /// desde las esquinas y el medio de la caja de la copa (arriba y abajo) hasta que tocan el suelo; si alguno lo toca dentro
        /// del límite, a la altura de medio gato, la copa lo tapa.
        /// </summary>
        static bool CHidesWalkableGame(Vector3 foot, float yaw, Bounds crown)
        {
            float run = 1f / Mathf.Tan(CIsoElevacion * Mathf.Deg2Rad);
            Quaternion q = Quaternion.Euler(0f, yaw, 0f);
            Vector3 mid = crown.center;
            for (int i = 0; i <= 2; i++)
                for (int k = 0; k <= 2; k++)
                    foreach (float y in new[] { crown.min.y, crown.max.y })
                    {
                        // La copa es de racimos con huecos: se encoge un 10 % hacia su centro.
                        var local = new Vector3(Mathf.Lerp(crown.min.x, crown.max.x, i / 2f), y, Mathf.Lerp(crown.min.z, crown.max.z, k / 2f));
                        local = new Vector3(mid.x + (local.x - mid.x) * 0.9f, y, mid.z + (local.z - mid.z) * 0.9f);
                        Vector3 p = foot + q * local;
                        for (float drop = 0.25f; drop < 16f; drop += 0.25f)
                        {
                            float x = p.x, z = p.z + drop * run, h = p.y - drop;
                            if (h > CFloorAt(x, z) + 0.45f) continue;
                            if (CInsideLimit(x, z)) return true;
                            break;
                        }
                    }
            return false;
        }

        /// <summary>Caja de la copa de un árbol del kit, en sus coordenadas (la de su FBX si no está en la tabla).</summary>
        static Bounds CCrown(string piece)
        {
            if (CArboles.TryGetValue(piece, out var spec)) return spec.crown;
            Bounds b = CorazonBounds(piece);
            b.SetMinMax(new Vector3(b.min.x, b.max.y * 0.45f, b.min.z), b.max);
            return b;
        }

        /// <summary>La copa de un árbol plantado en (x, z) con ese giro: ¿tapa algo que se recorre con alguna de las dos cámaras?</summary>
        static bool CTreeHides(string piece, float x, float z, float yaw, out bool painting)
        {
            Bounds crown = CCrown(piece);
            Vector3 foot = new Vector3(x, CGround(x, z) - 0.1f, z);
            Vector3 center = foot + Quaternion.Euler(0f, yaw, 0f) * crown.center;
            painting = CHidesWalkable(center, Mathf.Max(crown.extents.x, crown.extents.z), crown.extents.y);
            return painting || CHidesWalkableGame(foot, yaw, crown);
        }

        /// <summary>¿Sale el árbol en la pintura? (algo de su silueta dentro del encuadre).</summary>
        static bool CInPainting(float x, float z, Bounds crown)
        {
            var foot = new Vector3(x, CGround(x, z), z);
            if (foot.z - CCamZ < 1f) return false;
            Vector2 a = CPixel(foot), top = CPixel(foot + Vector3.up * crown.max.y);
            float half = Mathf.Max(crown.extents.x, crown.extents.z) * CFocal / (foot.z - CCamZ);
            return a.x + half > 0f && a.x - half < CConceptWidth && top.y < CConceptHeight && a.y > 0f;
        }

        /// <summary>¿Entra la copa (de radio r) en la del Corazón Blanco? Su copa ocupa en planta x −10,1…9,7 y z 1,7…13,9.</summary>
        static bool CInHeartCrown(float x, float z, float r)
        {
            float ex = x / (9.9f + r * 0.8f), ez = (z - 7.77f) / (6.1f + r * 0.8f);
            return ex * ex + ez * ez < 1f;
        }

        static void BuildCorazonForest(Transform world)
        {
            Transform forest = Group("Bosque", world);
            var random = new System.Random(4242);
            float R(float a, float b) => a + (float)random.NextDouble() * (b - a);
            var planted = new List<Vector2>();
            int rejectedPainting = 0, rejectedGame = 0;

            bool Free(string piece, float x, float z, float yaw, float spacing, float nearLimit = 1.8f)
            {
                if (x < CTerrainMinX + 1.5f || x > CTerrainMaxX - 1.5f || z < CTerrainMinZ + 1.5f || z > CTerrainMaxZ - 1.5f) return false;
                var p = new Vector2(x, z);
                foreach (Vector2 q in planted)
                    if ((q - p).sqrMagnitude < spacing * spacing) return false;
                if (CLimitDistance(x, z) < nearLimit || CPolylineDistance(cArroyo, x, z, out _, out _) < 2.2f) return false;
                foreach (var (q, r) in corazonFootprints)
                    if ((q - p).magnitude < r + 0.9f) return false;
                Bounds crown = CCrown(piece);
                if (CInHeartCrown(x, z, Mathf.Max(crown.extents.x, crown.extents.z))) return false;
                if (CTreeHides(piece, x, z, yaw, out bool painting))
                {
                    if (painting) rejectedPainting++;
                    else rejectedGame++;
                    return false;
                }
                return true;
            }

            GameObject Tree(Transform parent, string piece, float x, float z, float yaw, bool fades, bool shadows = true)
            {
                Transform tree = Group(piece, parent);
                tree.localPosition = new Vector3(x, CGround(x, z) - 0.1f, z);
                GameObject go = CKit(piece, tree, Vector3.zero, yaw, 1f, shadows);
                // Los que quedan cerca de lo que se recorre se desvanecen si tapan al gato, con la caja de su copa (que empieza a
                // 2,5 m o más: no corta el paso).
                if (fades) COccluderBox(go, CCrown(piece));
                planted.Add(new Vector2(x, z));
                return go;
            }

            // ---- 1. Los árboles grandes de la pintura, con el tronco a la vista (E57), por su píxel.
            Transform painted = Group("Árboles pintados", forest);
            var paintedHide = new List<string>();
            foreach (var (name, piece, px, py, h, giro) in CSitios)
            {
                if (!piece.StartsWith("Arbol")) continue;
                Vector3 at = CPx(px, py, h);
                if (CTreeHides(piece, at.x, at.z, giro, out bool byPainting)) paintedHide.Add($"{name} ({(byPainting ? "con la cámara de la pintura, que lo pinta ahí" : "con la cámara de juego")})");
                Tree(painted, piece, at.x, at.z, giro, true).transform.parent.name = $"{piece} ({name})";
            }

            // ---- 2. Primera fila: a lo largo del límite, por fuera, cada 4–5 m.
            Transform first = Group("Primera fila", forest);
            string[] near = { "Arbol_Bosque_A", "Arbol_Bosque_B", "Arbol_Bosque_C" };
            for (int i = 0; i < CLimite.Length; i++)
            {
                Vector2 a = CLimite[i], b = CLimite[(i + 1) % CLimite.Length];
                float length = Vector2.Distance(a, b);
                Vector2 along = (b - a) / Mathf.Max(length, 1e-4f);
                // Fuera del límite queda a la izquierda de quien lo recorre en el sentido de la tabla (agujas del reloj).
                var outward = new Vector2(-along.y, along.x);
                // En cada sitio se prueba de cerca a lejos (2,4 a 5,6 m por fuera) y con las tres piezas, de copa más estrecha a más
                // ancha: junto a un sendero que sigue hacia el norte, una copa tiene que quedar a su radio o más del borde, o lo tapa.
                for (float s = R(0f, 2f); s < length; s += R(3.4f, 4.4f))
                {
                    bool done = false;
                    foreach (float off in new[] { 2.4f, 3.2f, 4.0f, 4.8f, 5.6f })
                    {
                        foreach (string piece in new[] { "Arbol_Bosque_A", near[random.Next(near.Length)], "Arbol_Bosque_C" })
                        {
                            Vector2 p = a + along * s + outward * (off + R(-0.3f, 0.3f));
                            float yaw = R(0f, 360f);
                            if (!Free(piece, p.x, p.y, yaw, 3.4f)) continue;
                            Tree(first, piece, p.x, p.y, yaw, true);
                            done = true;
                            break;
                        }
                        if (done) break;
                    }
                }
            }

            // ---- 3. Segundo anillo, hasta unos 10 m del límite: árboles con tronco y de fondo mezclados.
            Transform second = Group("Segundo anillo", forest);
            for (float gz = CTerrainMinZ + 2f; gz < CTerrainMaxZ - 2f; gz += 4.4f)
                for (float gx = CTerrainMinX + 2f; gx < CTerrainMaxX - 2f; gx += 4.4f)
                {
                    for (int attempt = 0; attempt < 3; attempt++)
                    {
                        float x = gx + R(-1.6f, 1.6f), z = gz + R(-1.6f, 1.6f), d = CLimitDistance(x, z);
                        if (d < 3.5f || d > 10.5f) continue;
                        string piece = random.NextDouble() < 0.45 ? near[random.Next(near.Length)] : random.Next(2) == 0 ? "Arbol_Fondo_A" : "Arbol_Fondo_B";
                        float yaw = R(0f, 360f);
                        if (!Free(piece, x, z, yaw, 3.8f)) continue;
                        Tree(second, piece, x, z, yaw, false);
                        break;
                    }
                }

            // ---- 4. Fondo: árboles de copa grande hasta 22 m del límite y en todo lo que enseña la pintura.
            Transform back = Group("Fondo", forest);
            for (float gz = CTerrainMinZ + 2f; gz < CTerrainMaxZ - 2f; gz += 5.2f)
                for (float gx = CTerrainMinX + 2f; gx < CTerrainMaxX - 2f; gx += 5.2f)
                {
                    for (int attempt = 0; attempt < 3; attempt++)
                    {
                        float x = gx + R(-1.8f, 1.8f), z = gz + R(-1.8f, 1.8f), d = CLimitDistance(x, z);
                        string piece = random.Next(2) == 0 ? "Arbol_Fondo_A" : "Arbol_Fondo_B";
                        if (d < 7f || (d > 22f && !CInPainting(x, z, CCrown(piece)))) continue;
                        float yaw = R(0f, 360f);
                        if (!Free(piece, x, z, yaw, 4.6f)) continue;
                        // Lejos de lo que se recorre no dan sombra (no la ve nadie y cuesta).
                        Tree(back, piece, x, z, yaw, false, shadows: d < 12f);
                        break;
                    }
                }

            // ---- 4b. Las esquinas de abajo (2026-11-25): en la pintura son copas hasta el borde; en Unity salían de hierba oscura. Se
            // prueban más sitios, en una rejilla de 2,2 m y con cuatro giros, al sur y a los lados de lo que se recorre, con el mismo
            // filtro (ninguna copa tapa lo que se recorre con la cámara de juego ni el agua que la pintura enseña).
            Transform corners = Group("Esquinas de abajo", forest);
            string[] cornerPieces = { "Arbol_Bosque_A", "Arbol_Fondo_A", "Arbol_Bosque_B" };
            for (float gz = -42f; gz < -14f; gz += 2.2f)
                for (float gx = -30f; gx < 30f; gx += 2.2f)
                {
                    float x = gx + R(-0.7f, 0.7f), z = gz + R(-0.7f, 0.7f);
                    Vector2 pixel = CPixel(new Vector3(x, CGround(x, z), z));
                    if (pixel.x > 430f && pixel.x < 960f) continue;   // el centro de abajo es el camino y el arroyo
                    if (CLimitDistance(x, z) < 1.8f || !CInPainting(x, z, CCrown("Arbol_Fondo_A"))) continue;
                    bool done = false;
                    foreach (string piece in cornerPieces)
                    {
                        for (int k = 0; k < 2 && !done; k++)
                        {
                            float yaw = R(0f, 360f);
                            if (!Free(piece, x, z, yaw, 3.0f)) continue;
                            Tree(corners, piece, x, z, yaw, false, shadows: CLimitDistance(x, z) < 12f);
                            done = true;
                        }
                        if (done) break;
                    }
                }

            // ---- 5. El suelo del bosque: matas y alguna roca con musgo o lavanda entre los troncos, hasta 10 m del límite (donde no
            // caben árboles, al sur de lo que se recorre, es lo que cierra el suelo, como en las esquinas de abajo de la pintura).
            Transform floor = Group("Suelo del bosque", forest);
            string[] undergrowth = { "Mata_A", "Mata_B", "Mata_A", "Mata_B", "Mata_B", "Roca_Musgo_A", "Roca_Musgo_B", "Hierba_Flores_A", "Lavanda_B" };
            int bushes = 0;
            for (int tries = 0; tries < 5000 && bushes < 320; tries++)
            {
                float x = R(CTerrainMinX + 2f, CTerrainMaxX - 2f), z = R(-74f, 26f), d = CLimitDistance(x, z);
                if (d < 0.5f || d > 10f || CPolylineDistance(cArroyo, x, z, out _, out _) < 1.6f) continue;
                var p = new Vector2(x, z);
                bool clear = true;
                foreach (Vector2 q in planted) clear &= (q - p).sqrMagnitude > 1.0f;
                foreach (var (q, r) in corazonFootprints) clear &= (q - p).magnitude > r + 0.2f;
                if (!clear || CInHeartCrown(x, z, 0f)) continue;
                string piece = undergrowth[random.Next(undergrowth.Length)];
                CKit(piece, floor, new Vector3(x, CGround(x, z) - 0.03f, z), R(0f, 360f));
                corazonFootprints.Add((p, 0.5f));
                bushes++;
            }

            // ---- 5b. El sotobosque de las esquinas de abajo (2026-11-25): lo que la pintura enseña en sus esquinas de abajo (de la fila
            // 790 al borde, a la izquierda del arroyo y a la derecha del sendero del este) es follaje hasta el borde, y en Unity quedaba
            // hierba oscura con matas sueltas. Donde no cabe un árbol, matas apretadas (cada 0,9 m), alguna hierba con flores y alguna
            // peña, fuera de lo que se recorre y sin tapar el agua que la pintura enseña.
            // También las bandas de los lados que la pintura enseña con sotobosque denso: al este del sendero (de la columna 1270) y
            // al oeste del arroyo (hasta la 200), hasta 8 m por fuera del límite.
            Transform carpetGroup = Group("Sotobosque de las esquinas", forest);
            string[] carpetPieces = { "Mata_A", "Mata_B", "Mata_A", "Mata_B", "Mata_B", "Hierba_Flores_A", "Mata_A", "Roca_Musgo_A" };
            int carpet = 0;
            for (float gz = -30f; gz < 12f; gz += 0.9f)
                for (float gx = -24f; gx < 24f; gx += 0.9f)
                {
                    float x = gx + R(-0.35f, 0.35f), z = gz + R(-0.35f, 0.35f);
                    float y = CGround(x, z);
                    Vector2 pixel = CPixel(new Vector3(x, y, z));
                    if (pixel.y > CConceptHeight + 30f || pixel.x < -40f || pixel.x > CConceptWidth + 40f) continue;
                    bool bottom = pixel.y >= 790f && (pixel.x <= 440f || pixel.x >= 970f);
                    bool sides = (pixel.x >= 1270f && pixel.y >= 420f) || (pixel.x <= 200f && pixel.y >= 380f);
                    if (!bottom && !sides) continue;
                    float outside = CLimitDistance(x, z);
                    // En los lados, desde 0,9 m fuera del límite: entre el sendero y el bosque la pintura deja una franja de hierba con rocas.
                    if (outside < (bottom ? 0.35f : 0.9f) || outside > (bottom ? 14f : 8f)) continue;
                    if (CArroyoCerca(x, z, out CArroyoMuestra s, out float d, out int lado) && d < CArroyoAncho(s, lado) + 1.0f) continue;
                    var p = new Vector2(x, z);
                    bool clear = true;
                    foreach (Vector2 q in planted) clear &= (q - p).sqrMagnitude > 0.8f * 0.8f;
                    foreach (var (q, r) in corazonFootprints) clear &= (q - p).magnitude > r * 0.7f;
                    if (!clear) continue;
                    string piece = carpetPieces[random.Next(carpetPieces.Length)];
                    float alto = piece.StartsWith("Mata") ? 0.75f : piece.StartsWith("Roca") ? 0.7f : 0.4f;
                    Vector2 top = CPixel(new Vector3(x, y + alto, z));
                    if (CArroyoTapado(top.x, top.y, z) || CArroyoTapado(top.x - 14f, top.y + 6f, z) || CArroyoTapado(top.x + 14f, top.y + 6f, z)) continue;
                    CKit(piece, carpetGroup, new Vector3(x, y - (piece.StartsWith("Roca") ? 0.2f : 0.03f), z), R(0f, 360f));
                    corazonFootprints.Add((p, 0.4f));
                    carpet++;
                }
            // Ninguna mata metida en un tronco, una peña o una pieza de fuera (CorazonExterior).
            // Y otra vez las de fuera: las peñas del bosque se ponen después que ellas.
            int forestMoved = 0, forestRemoved = 0;
            var groups = new List<Transform> { floor, carpetGroup, world.Find("Fuera del anillo/Matas y flores"), world.Find("Fuera del anillo/Orillas del arroyo/Plantas de las orillas") };
            foreach (Transform g in groups)
            {
                if (g == null) continue;
                var (m, r) = CPlantasFueraDeSolidos(g);
                forestMoved += m;
                forestRemoved += r;
            }
            Debug.Log($"[El Bosque] Corazón Blanco, matas del bosque y de fuera sacadas de lo sólido: {forestMoved} apartadas, {forestRemoved} quitadas");

            Debug.Log($"[El Bosque] Corazón Blanco, bosque: {planted.Count} árboles ({painted.childCount} pintados, {first.childCount} en la primera fila, " +
                      $"{second.childCount} en el segundo anillo, {back.childCount} de fondo, {corners.childCount} en las esquinas de abajo), {bushes} matas " +
                      $"y {carpet} en el sotobosque de las esquinas; descartados por tapar lo que se recorre: " +
                      $"{rejectedPainting} con la cámara de la pintura y {rejectedGame} con la de juego" +
                      (paintedHide.Count > 0 ? $"; árboles pintados que tapan algo: {string.Join(", ", paintedHide)}" : ""));

            // ---- Límite: un muro invisible por cada lado, del suelo a 3 m por encima del más alto de sus puntas.
            Transform limits = Group("Límite (bloqueo)", world);
            for (int i = 0; i < CLimite.Length; i++)
            {
                Vector2 a = CLimite[i], b = CLimite[(i + 1) % CLimite.Length];
                float ya = CGround(a.x, a.y), yb = CGround(b.x, b.y), low = Mathf.Min(ya, yb) - 1f, high = Mathf.Max(ya, yb) + 3f;
                Vector3 mid = new Vector3((a.x + b.x) / 2f, (low + high) / 2f, (a.y + b.y) / 2f);
                BoxCollider box = Blocker("Límite", limits, mid, new Vector3(Vector2.Distance(a, b) + 0.4f, high - low, 0.4f));
                box.transform.localRotation = Quaternion.Euler(0f, CYawX(new Vector3(b.x - a.x, 0f, b.y - a.y)), 0f);
            }
        }
    }
}
