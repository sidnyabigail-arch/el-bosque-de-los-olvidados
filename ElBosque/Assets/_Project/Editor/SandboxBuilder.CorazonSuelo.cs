using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Las mallas generadas del Corazón Blanco, las únicas de la región (REGION_TERRENO de corazon.env), cada una en su
    /// objeto y con el pivote en su centro:
    ///   Corazon_Terreno                 el suelo de fuera: antepatio, plaza, orillas y lecho del arroyo, la subida, el
    ///                                   montículo de detrás del árbol y el suelo del bosque, más allá del encuadre por los
    ///                                   cuatro lados; hierba con manchas; con su colisión.
    ///   Corazon_Sector_0 … _6           el suelo de la arena, un objeto por sector (C13.03 los mueve por separado), con su
    ///                                   colisión y un faldón para que se vea su grueso si se hunden.
    ///   Corazon_Caminos_Entrada, _Este, _Subida   las cintas de losas de los caminos, con su colisión.
    ///   Corazon_Arroyo_Poza&lt;n&gt;, _Cascada&lt;n&gt;  el agua, una por poza y una por cascada (sombreador del río).
    /// Las copas lejanas que cerraban el encuadre (Corazon_Fondo, bultos generados) ya no hacen falta: el bosque del kit
    /// «vegetación» llega hasta el borde de la pintura y de lo que ve la cámara de juego (SandboxBuilder.CorazonBosque.cs).
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string CorazonMeshPath = CorazonModelFolder + "/Corazon_Mallas.asset";
        const float CTerrainCell = 0.6f, CTerrainMinX = -38f, CTerrainMaxX = 38f, CTerrainMinZ = -78f, CTerrainMaxZ = 58f;
        // Medio ancho del cauce: el agua llega a 0,8 y la orilla empieza a subir a 0,45 del eje.
        const float CArroyoMedio = 0.75f;

        static List<Vector3> cEntrada, cEsteAlto, cEsteBajo, cArroyo;
        static Vector3 cCampanario;

        static void BuildCorazonGround(Transform world)
        {
            cEntrada = CEntradaLine();
            cEsteAlto = CEsteAltoLine();
            cEsteBajo = CEsteBajoLine();
            cArroyo = CArroyo();
            cCampanario = CPx(CCampanarioPixel.x, CCampanarioPixel.y, CFuera);
            CArroyoPrepara();     // pozas, saltos y muestras del cauce (SandboxBuilder.CorazonArroyo.cs): de ellas sale CGround junto al agua
            Transform ground = Group("Suelo", world);
            BuildCorazonTerrain(ground);
            BuildCorazonSectors(ground);
            BuildCorazonPaths(ground);
            BuildCorazonArroyo(ground);
        }

        // ---------- Altura del terreno ----------

        /// <summary>x del tramo alto del sendero del este a la altura z (sus puntos van de norte a sur).</summary>
        static float CEsteAltoX(float z)
        {
            if (z >= cEsteAlto[0].z) return cEsteAlto[0].x;
            for (int i = 0; i < cEsteAlto.Count - 1; i++)
            {
                Vector3 a = cEsteAlto[i], b = cEsteAlto[i + 1];
                if (z <= a.z && z >= b.z) return Mathf.Lerp(a.x, b.x, Mathf.InverseLerp(a.z, b.z, z));
            }
            return cEsteAlto[cEsteAlto.Count - 1].x;
        }

        /// <summary>Cota del camino de la subida a la altura z (sus puntos van de norte a sur y bajan siempre).</summary>
        static float CSubidaCota(float z)
        {
            if (z >= CSubida[0].z) return CSubida[0].y;
            for (int i = 0; i < CSubida.Length - 1; i++)
            {
                Vector3 a = CSubida[i], b = CSubida[i + 1];
                if (z <= a.z && z >= b.z) return Mathf.Lerp(a.y, b.y, Mathf.InverseLerp(a.z, b.z, z));
            }
            return CSubida[CSubida.Length - 1].y;
        }

        /// <summary>
        /// Altura del suelo de fuera (sin contar las cintas de los caminos): −0,40 en todo lo que se recorre; el bancal del
        /// tramo alto del sendero del este a +0,08; la subida que baja hacia el sur con sus claros; el montículo de raíces de
        /// detrás del árbol; el bosque, que sube suave más allá del límite; y el cauce del arroyo, con sus orillas.
        /// </summary>
        static float CGround(float x, float z) => CGround(x, z, out _);

        static float CGround(float x, float z, out float stream) => CGround(x, z, out stream, false);

        /// <summary>
        /// Con <paramref name="terreno"/>, la altura de la malla del terreno: junto al arroyo se hunde bajo la malla del lecho
        /// (CArroyoTerreno). Sin él, lo que se ve y se pisa (CArroyoSuperficie): el lecho, sus paredes y la orilla.
        /// </summary>
        static float CGround(float x, float z, out float stream, bool terreno)
        {
            float r = Mathf.Sqrt(x * x + z * z);
            stream = CPolylineDistance(cArroyo, x, z, out float water, out _);
            // Bajo el sello: dentro de la grada 1 (que baja a −0,20), para que bajo las gradas de arriba no quede un hueco cerrado.
            var (_, _, sx, sz, sr, _) = CSello[0];
            if ((x - sx) * (x - sx) + (z - sz) * (z - sz) < (sr - 0.35f) * (sr - 0.35f)) return -0.15f;
            // Bajo la arena: por debajo del faldón de los sectores; en la abertura de la entrada, no (a los lados de la escalinata
            // quedaría un hoyo).
            float rumbo = CRumbo(x, z);
            bool entrance = rumbo > CPilarRumbo(CEntradaDesde) - 1f && rumbo < CPilarRumbo(CEntradaHasta) + 1f;
            if (r < CAnilloDentro + 0.1f) return entrance ? CFuera - 0.03f : CCimiento - 0.1f;
            float h = CFuera;

            // La subida: el suelo baja con el camino, y los dos claros son rellanos. La cota sale de la z (el camino baja siempre hacia
            // el sur), no del punto del camino más cercano: con este, donde el más cercano saltaba de un tramo a otro el suelo se cortaba
            // a plomo (en z −38 de x 6 a 38, en z −26 al oeste y junto a los claros; vuelta a pie, 2026-11-25).
            if (z < -26f)
            {
                h = Mathf.Min(CFuera, CSubidaCota(z));
                foreach (var (_, cx, cz, cr, ch) in CClaros)
                {
                    float d = Mathf.Sqrt((x - cx) * (x - cx) + (z - cz) * (z - cz));
                    h = Mathf.Lerp(h, ch, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(cr + 3f, cr, d)));
                }
            }

            // Bancal del tramo alto del sendero del este: a +0,08 desde 1,2 m al oeste del eje hacia el este, bajando a −0,40
            // en 1,4 m; no llega al pie del pretil.
            // Pasada la punta norte del sendero se funde con el suelo de fuera en 3,5 m: antes seguía recto hacia el norte por todo el
            // bosque, como un lomo de 0,48 m en x ≈ 8,5.
            // Por el sur acaba en la escalera: sube a lo largo de ella (en sus ejes, de z −0,1 a 1,2) un poco por debajo de cada huella,
            // para que se vean sus peldaños y sus dados. Antes subía de z −17,9 a −16,7 y la tapaba entera (vuelta a pie, 2026-11-25).
            float stairZ = (Quaternion.Euler(0f, -CEscaleraSenderoGiro, 0f) * new Vector3(x - CEscaleraSendero.x, 0f, z - CEscaleraSendero.z)).z;
            float wz = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.1f, 1.2f, stairZ))
                       * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(cEsteAlto[0].z + 1.5f, cEsteAlto[0].z + 5f, z)));
            float wx = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-2.6f, -1.2f, x - CEsteAltoX(z)));
            float wr = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(CAnilloFuera + 0.1f, CAnilloFuera + 0.85f, r));
            // Donde el sendero pasa pegado al pretil (su borde de dentro a menos de 0,8–2 m de la cara de fuera, al noreste) el bancal
            // llega hasta el pie del pretil: si no, entre el muro y la cinta quedaba una zanja y la cinta asomaba 0,42 m sobre la hierba
            // por su borde de dentro (vuelta a pie, 2026-11-25). Ahí el pretil se ve 0,48 m más bajo desde fuera.
            float pathGap = new Vector2(CEsteAltoX(z), z).magnitude - CSenderoAncho / 2f - CAnilloFuera;
            wr = Mathf.Max(wr, 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.8f, 2.0f, pathGap)));
            h = Mathf.Lerp(h, CSenderoAlto, wz * wx * wr);

            // Montículo de raíces detrás del árbol (rumbos 300–60).
            float north = Mathf.Clamp01(Mathf.Cos(CRumbo(x, z) * Mathf.Deg2Rad) * 2f - 1f);
            h += 1.3f * north * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(CAnilloFuera, CAnilloFuera + 4f, r));

            // El bosque: más allá del límite el suelo sube con lomas suaves (no se pisa: lo cierra el límite).
            float outside = CLimitDistance(x, z);
            if (outside > 0f)
            {
                float big = Mathf.PerlinNoise(x * 0.11f + 17.3f, z * 0.11f + 5.9f) - 0.5f;
                float small = Mathf.PerlinNoise(x * 0.37f + 3.1f, z * 0.37f + 41.7f) - 0.5f;
                h += Mathf.Min(Mathf.Max(0f, outside - 0.6f) * 0.2f, 1.6f) + (big * 1.2f + small * 0.35f) * Mathf.Clamp01(outside / 3f);
            }

            // El campanario está sobre la orilla: su zócalo de peñas no deja que el cauce le coma el suelo.
            if (new Vector2(x - cCampanario.x, z - cCampanario.z).magnitude < 2.75f) return h;
            // El cauce (SandboxBuilder.CorazonArroyo.cs): pozas anchas con su lecho y paredes de peña; la orilla del claro sube al
            // suelo de fuera y la del bosque se queda 0,45 sobre el agua, para que la cámara vea el agua por encima.
            return terreno ? CArroyoTerreno(x, z, h) : CArroyoSuperficie(x, z, h);
        }

        // Materiales del terreno, por orden de submalla.
        static readonly string[] CTerrainMaterials = { "HierbaCorazon", "HierbaBosque", "TierraOrilla", "LechoArroyo" };

        static void BuildCorazonTerrain(Transform parent)
        {
            int nx = Mathf.CeilToInt((CTerrainMaxX - CTerrainMinX) / CTerrainCell), nz = Mathf.CeilToInt((CTerrainMaxZ - CTerrainMinZ) / CTerrainCell);
            var vertices = new List<Vector3>((nx + 1) * (nz + 1));
            var streamDistance = new float[(nx + 1) * (nz + 1)];
            for (int j = 0; j <= nz; j++)
                for (int i = 0; i <= nx; i++)
                {
                    float x = CTerrainMinX + i * CTerrainCell, z = CTerrainMinZ + j * CTerrainCell;
                    float y = CGround(x, z, out float stream, true);
                    streamDistance[vertices.Count] = stream;
                    vertices.Add(new Vector3(x, y, z));
                }
            var triangles = new List<int>[CTerrainMaterials.Length];
            for (int m = 0; m < triangles.Length; m++) triangles[m] = new List<int>();
            void Triangle(int a, int b, int c)
            {
                Vector3 pa = vertices[a], pb = vertices[b], pc = vertices[c];
                Vector3 n = Vector3.Cross(pb - pa, pc - pa).normalized;
                Vector3 center = (pa + pb + pc) / 3f;
                float stream = Mathf.Min(streamDistance[a], Mathf.Min(streamDistance[b], streamDistance[c]));
                // La tierra de orilla, solo en las orillas del arroyo: en el bosque, las lomas con pendiente salían como placas pardas sueltas.
                int material = stream < CArroyoMedio + 0.05f ? 3 : n.y < 0.8f && stream < 6f ? 2 : CLimitDistance(center.x, center.z) > 1.5f ? 1 : 0;
                triangles[material].Add(a); triangles[material].Add(b); triangles[material].Add(c);
            }
            for (int j = 0; j < nz; j++)
                for (int i = 0; i < nx; i++)
                {
                    int a = j * (nx + 1) + i, b = a + 1, c = a + nx + 2, d = a + nx + 1;
                    // Vista desde arriba en sentido horario: a (abajo izquierda), d (arriba izquierda), c, b. Se parte por la
                    // diagonal que menos desnivel salva.
                    if (Mathf.Abs(vertices[a].y - vertices[c].y) <= Mathf.Abs(vertices[b].y - vertices[d].y))
                    {
                        Triangle(a, d, c);
                        Triangle(a, c, b);
                    }
                    else
                    {
                        Triangle(a, d, b);
                        Triangle(b, d, c);
                    }
                }
            var mesh = new Mesh { name = "Corazon_Terreno", indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices);
            mesh.subMeshCount = triangles.Length;
            for (int m = 0; m < triangles.Length; m++) mesh.SetTriangles(triangles[m], m);
            mesh.RecalculateNormals();
            var materials = new Material[CTerrainMaterials.Length];
            for (int m = 0; m < materials.Length; m++) materials[m] = CMat(CTerrainMaterials[m]);
            CMeshObject("Corazon_Terreno", parent, mesh, materials, collider: true);
        }

        // ---------- Sectores de la arena (§4.2) ----------

        static void BuildCorazonSectors(Transform parent)
        {
            Transform arena = Group("Arena (sectores)", parent);
            Material paving = CMat("AdoquinArena");
            // El nicho S es pasante: su suelo queda a ras de la arena y la arena no lo cubre.
            Vector3 niche = CNichoOrigen(2);
            bool InNiche(Vector3 p) => Mathf.Abs(p.x - niche.x) < 1.1f && Mathf.Abs(p.z - niche.z) < 1.0f;
            const int rows = 12;
            const float skirt = 0.5f;
            foreach (var (name, from, to) in CSectores)
            {
                // Rumbo de cada borde a cada fracción del radio (las juntas son una S suave, no un radio recto).
                var a0 = new float[rows + 1];
                var a1 = new float[rows + 1];
                for (int t = 0; t <= rows; t++)
                {
                    Vector3 pa = CJuntaPoint(from, t / (float)rows), pb = CJuntaPoint(to, t / (float)rows);
                    a0[t] = CRumbo(pa.x, pa.z);
                    a1[t] = CRumbo(pb.x, pb.z);
                    if (a1[t] < a0[t]) a1[t] += 360f;
                }
                int columns = Mathf.Max(4, Mathf.CeilToInt((a1[rows / 2] - a0[rows / 2]) / 3f));
                var grid = new Vector3[rows + 1, columns + 1];
                for (int t = 0; t <= rows; t++)
                    for (int u = 0; u <= columns; u++)
                    {
                        float rumbo = Mathf.Lerp(a0[t], a1[t], u / (float)columns);
                        grid[t, u] = CPolar(rumbo, Mathf.Lerp(CSectorDentro(rumbo), CSectorOuter(rumbo), t / (float)rows));
                    }
                var m = new CMalla(1);
                Vector3 down = Vector3.down * skirt;
                for (int t = 0; t < rows; t++)
                    for (int u = 0; u < columns; u++)
                    {
                        Vector3 p = grid[t, u], q = grid[t + 1, u], s = grid[t + 1, u + 1], v = grid[t, u + 1];
                        if (InNiche(p) && InNiche(q) && InNiche(s) && InNiche(v)) continue;
                        m.Quad(0, p, q, s, v, Vector3.up);
                    }
                // Faldones: los cuatro bordes bajan medio metro (si C13.03 hunde o levanta un sector, se ve su grueso).
                for (int u = 0; u < columns; u++)
                {
                    m.Quad(0, grid[0, u], grid[0, u + 1], grid[0, u + 1] + down, grid[0, u] + down, -(grid[0, u] + grid[0, u + 1]));
                    m.Quad(0, grid[rows, u], grid[rows, u + 1], grid[rows, u + 1] + down, grid[rows, u] + down, grid[rows, u] + grid[rows, u + 1]);
                }
                for (int t = 0; t < rows; t++)
                {
                    Vector3 side0 = CPolar(a0[t] - 90f, 1f), side1 = CPolar(a1[t] + 90f, 1f);
                    m.Quad(0, grid[t, 0], grid[t + 1, 0], grid[t + 1, 0] + down, grid[t, 0] + down, side0);
                    m.Quad(0, grid[t, columns], grid[t + 1, columns], grid[t + 1, columns] + down, grid[t, columns] + down, side1);
                }
                Mesh mesh = m.ToMesh(name);
                CMeshObject(name, arena, mesh, new[] { paving }, collider: true);
            }
        }

        /// <summary>
        /// Radio de fuera de un sector: 0,2 m bajo el muro, salvo en la abertura de la entrada, donde acaba sobre el peldaño de
        /// arriba de la escalinata (a ras de la arena) para que su faldón no le corte el paso.
        /// </summary>
        static float CSectorOuter(float rumbo)
        {
            float e0 = CPilarRumbo(CEntradaDesde), e1 = CPilarRumbo(CEntradaHasta);
            float w = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(e0 + 0.5f, e0 + 2.5f, rumbo)) * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(e1 - 2.5f, e1 - 0.5f, rumbo)));
            return Mathf.Lerp(CSectorFuera, 9.15f, w);
        }

        // ---------- Caminos (§4.8): cintas de losas ----------

        static void BuildCorazonPaths(Transform parent)
        {
            Transform paths = Group("Caminos", parent);
            Material slabs = CMat("LosaCamino");
            var entrada = new CMalla(1);
            CRibbon(entrada, cEntrada, z => Mathf.Lerp(CCaminoAncho, CCaminoAnchoPlaza, Mathf.Clamp01(1f - Mathf.Abs(z + 20.5f) / 2.5f)));
            CMeshObject("Corazon_Caminos_Entrada", paths, entrada.ToMesh("Corazon_Caminos_Entrada"), new[] { slabs }, collider: true);
            var este = new CMalla(1);
            CRibbon(este, cEsteAlto, _ => CSenderoAncho);
            CRibbon(este, cEsteBajo, _ => CSenderoAncho);
            CMeshObject("Corazon_Caminos_Este", paths, este.ToMesh("Corazon_Caminos_Este"), new[] { slabs }, collider: true);
            var subida = new CMalla(1);
            // La subida pasa por los rellanos de los claros: su cinta sigue el terreno, no la recta entre sus puntos.
            CRibbon(subida, new List<Vector3>(CSubida), _ => CCaminoAncho, followGround: true);
            CMeshObject("Corazon_Caminos_Subida", paths, subida.ToMesh("Corazon_Caminos_Subida"), new[] { slabs }, collider: true);
        }

        /// <summary>Muestras cada 0,25 m de una polilínea (para cintas y para colocar piezas a lo largo).</summary>
        static List<Vector3> CSample(IList<Vector3> line, float step = 0.25f)
        {
            var samples = new List<Vector3>();
            for (int i = 0; i < line.Count - 1; i++)
            {
                int n = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(line[i], line[i + 1]) / step));
                for (int k = 0; k < n; k++) samples.Add(Vector3.Lerp(line[i], line[i + 1], k / (float)n));
            }
            samples.Add(line[line.Count - 1]);
            return samples;
        }

        /// <summary>Muestras cada <paramref name="step"/> m a lo largo de la polilínea, por su largo (no por tramos): para las curvas
        /// densas (los senderos suavizados tienen un punto cada 0,25 m) da el mismo paso que en una polilínea de pocos puntos.</summary>
        static List<Vector3> CSampleArc(IList<Vector3> line, float step)
        {
            var samples = new List<Vector3> { line[0] };
            float carry = 0f;
            for (int i = 0; i < line.Count - 1; i++)
            {
                Vector3 a = line[i], b = line[i + 1];
                float len = Vector3.Distance(a, b), at = step - carry;
                while (at <= len)
                {
                    samples.Add(Vector3.Lerp(a, b, at / Mathf.Max(len, 1e-6f)));
                    at += step;
                }
                carry = len - (at - step);
            }
            if ((samples[samples.Count - 1] - line[line.Count - 1]).sqrMagnitude > 0.01f) samples.Add(line[line.Count - 1]);
            return samples;
        }

        static Vector3 CFlat(Vector3 v)
        {
            v.y = 0f;
            return v.sqrMagnitude > 1e-10f ? v.normalized : Vector3.forward;
        }

        /// <summary>Cinta de 3 cm sobre la polilínea, con su canto (baja 0,15) y los bordes a inglete en los codos.</summary>
        static void CRibbon(CMalla m, IList<Vector3> line, System.Func<float, float> width, bool followGround = false)
        {
            List<Vector3> s = CSample(line);
            if (followGround)
                for (int i = 0; i < s.Count; i++) s[i] = new Vector3(s[i].x, CGround(s[i].x, s[i].z), s[i].z);
            var left = new List<Vector3>();
            var right = new List<Vector3>();
            for (int i = 0; i < s.Count; i++)
            {
                Vector3 before = CFlat(s[i] - s[Mathf.Max(i - 1, 0)]), after = CFlat(s[Mathf.Min(i + 1, s.Count - 1)] - s[i]);
                if (i == 0) before = after;
                if (i == s.Count - 1) after = before;
                Vector3 t = (before + after).normalized;
                Vector3 n = new Vector3(-t.z, 0f, t.x);
                float miter = width(s[i].z) / 2f / Mathf.Max(0.6f, Vector3.Dot(t, before));
                left.Add(s[i] + n * miter + Vector3.up * 0.03f);
                right.Add(s[i] - n * miter + Vector3.up * 0.03f);
            }
            Vector3 down = Vector3.down * 0.15f;
            for (int i = 0; i < s.Count - 1; i++)
            {
                m.Quad(0, left[i], left[i + 1], right[i + 1], right[i], Vector3.up);
                m.Quad(0, left[i], left[i + 1], left[i + 1] + down, left[i] + down, left[i] - right[i]);
                m.Quad(0, right[i], right[i + 1], right[i + 1] + down, right[i] + down, right[i] - left[i]);
            }
        }

        // ---------- El arroyo: una malla por poza y una por cascada ----------

        static Material CorazonStreamMaterial() => CorazonSpecialMaterial("Corazon agua del arroyo", "ElBosque/Agua", m =>
        {
            // Agua azul de la pintura, (96, 109, 137) de fondo y (87, 91, 111) de media con la espuma, y espuma blanca en las
            // caídas. Con la luz del anochecer (fría, tenue, sin sol) salía casi negra, (39, 48, 44): el agua toma poco de la luz
            // de la escena (_LightAmount) y guarda su azul, como lo guarda en la pintura.
            // Recalibrada sin tonemapper (2026-11-25): en doce puntos de agua lisa de cada imagen, desde la cámara de la pintura, la
            // pintura daba de media (80, 105, 140) —honda (57, 80, 105), reflejos (107, 135, 182)— y la captura (71, 86, 128): más oscura
            // y de un azul más morado. Cada color, multiplicado en lineal por (1,27, 1,52, 1,21) y, tras medir otra vez (71, 98, 138),
            // por (1,2, 1,12, 1,02).
            m.SetColor("_BaseColor", new Color(0.5f, 0.61f, 0.7f));
            m.SetColor("_DeepColor", new Color(0.345f, 0.44f, 0.54f));
            m.SetColor("_DarkColor", new Color(0.26f, 0.34f, 0.435f));
            m.SetColor("_CrestColor", new Color(0.8f, 0.9f, 0.97f));
            m.SetColor("_FoamColor", new Color(0.95f, 0.97f, 1f));
            m.SetColor("_SkyColor", new Color(0.66f, 0.79f, 0.88f));
            m.SetColor("_ShadeColor", new Color(0.7f, 0.72f, 0.88f));
            m.SetFloat("_FlowSpeed", 0.6f);
            m.SetFloat("_CascadeSpeed", AguaMaterial.CascadeSpeedUp);
            m.SetFloat("_StreakAmount", 0.5f);
            m.SetFloat("_BankFoam", 0.15f);
            m.SetFloat("_Sparkle", 0.6f);
            m.SetFloat("_LightAmount", 0.3f);
        });

        // ---------- Utilidades ----------

        /// <summary>
        /// Objeto de una malla generada, con el pivote en el centro de su geometría (no en el origen del mundo): la malla se
        /// construye en coordenadas del mundo y aquí se le resta su centro, que pasa a ser la posición del objeto.
        /// </summary>
        static GameObject CMeshObject(string name, Transform parent, Mesh mesh, Material[] materials, bool collider, bool shadows = true)
        {
            Vector3 center = mesh.bounds.center;
            var vertices = new List<Vector3>();
            mesh.GetVertices(vertices);
            for (int i = 0; i < vertices.Count; i++) vertices[i] -= center;
            mesh.SetVertices(vertices);
            mesh.RecalculateBounds();
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.position = center;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = materials;
            if (!shadows) renderer.shadowCastingMode = ShadowCastingMode.Off;
            if (collider) go.AddComponent<MeshCollider>().sharedMesh = mesh;
            corazonMeshes.Add(mesh);
            return go;
        }

        /// <summary>Guarda todas las mallas generadas (y las de las piezas de prueba) en un solo recurso.</summary>
        static void SaveCorazonMeshes()
        {
            if (corazonMeshes.Count == 0) return;
            if (!AssetDatabase.IsValidFolder(CorazonModelFolder)) AssetDatabase.CreateFolder(Root + "/Art/Models", "Corazon");
            AssetDatabase.DeleteAsset(CorazonMeshPath);
            AssetDatabase.CreateAsset(corazonMeshes[0], CorazonMeshPath);
            for (int i = 1; i < corazonMeshes.Count; i++) AssetDatabase.AddObjectToAsset(corazonMeshes[i], CorazonMeshPath);
            AssetDatabase.SaveAssets();
        }
    }
}
