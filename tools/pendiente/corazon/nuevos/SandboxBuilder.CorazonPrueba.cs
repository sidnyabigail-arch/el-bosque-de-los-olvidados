using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Piezas de prueba del Corazón Blanco: una por pieza del catálogo (§8 del plano), con su nombre, sus medidas
    /// (ancho × alto × fondo), su origen (centro de su apoyo, frente hacia −z), el color de su material y su
    /// colisión. No son las piezas: son el sitio que ocupará cada una mientras su kit no exista, para que la escena
    /// y la comprobación de la cámara se puedan hacer ya. En cuanto la pieza llega en un FBX, <see cref="CKit"/>
    /// pone la suya en el mismo objeto y esta deja de usarse.
    ///
    /// La forma es la justa para leer la composición: cajas, prismas, cuñas, peldaños, huecos (arcos y nichos que se
    /// atraviesan), tubos (raíces y conductos) y bultos (copas, rocas, matas). Nada de esto se queda: el informe
    /// del constructor dice qué piezas son todavía de prueba.
    /// </summary>
    public static partial class SandboxBuilder
    {
        enum CCol { Ninguna, Caja, Malla, Partes, Tronco, Capsula }

        class CPrueba
        {
            public string[] Materials;
            public CCol Col;
            public System.Action<CMalla> Build;
            public bool Shadows = true;
            public float TrunkRadius = 0.5f, TrunkHeight = 4f;
            /// <summary>Cajas sólidas de la pieza de prueba (las rellena <see cref="CTestMesh"/>).</summary>
            public List<Bounds> Solids = new List<Bounds>();
        }

        /// <summary>Malla con varias submallas (una por material), caras planas y cajas sólidas apuntadas.</summary>
        class CMalla
        {
            public readonly List<Vector3> V = new List<Vector3>();
            public readonly List<Vector3> N = new List<Vector3>();
            public readonly List<int>[] T;
            public readonly List<Bounds> Solids = new List<Bounds>();

            public CMalla(int submeshes)
            {
                T = new List<int>[Mathf.Max(1, submeshes)];
                for (int i = 0; i < T.Length; i++) T[i] = new List<int>();
            }

            /// <summary>Triángulo plano; se ordena solo para que su cara mire hacia <paramref name="outward"/>.</summary>
            public void Tri(int s, Vector3 a, Vector3 b, Vector3 c, Vector3 outward)
            {
                Vector3 n = Vector3.Cross(b - a, c - a);
                if (n.sqrMagnitude < 1e-12f) return;
                if (Vector3.Dot(n, outward) < 0f) { (b, c) = (c, b); n = -n; }
                n.Normalize();
                int k = V.Count;
                V.Add(a); V.Add(b); V.Add(c);
                N.Add(n); N.Add(n); N.Add(n);
                T[s].Add(k); T[s].Add(k + 1); T[s].Add(k + 2);
            }

            /// <summary>Cuadrilátero plano (a, b, c, d en orden alrededor) que mira hacia <paramref name="outward"/>.</summary>
            public void Quad(int s, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 outward)
            {
                Tri(s, a, b, c, outward);
                Tri(s, a, c, d, outward);
            }

            public void Box(int s, Vector3 min, Vector3 max, bool solid = false)
            {
                Vector3 p000 = min, p111 = max;
                Vector3 p100 = new Vector3(max.x, min.y, min.z), p010 = new Vector3(min.x, max.y, min.z), p001 = new Vector3(min.x, min.y, max.z);
                Vector3 p110 = new Vector3(max.x, max.y, min.z), p101 = new Vector3(max.x, min.y, max.z), p011 = new Vector3(min.x, max.y, max.z);
                Quad(s, p010, p110, p111, p011, Vector3.up);
                Quad(s, p000, p100, p101, p001, Vector3.down);
                Quad(s, p000, p100, p110, p010, Vector3.back);
                Quad(s, p001, p101, p111, p011, Vector3.forward);
                Quad(s, p000, p001, p011, p010, Vector3.left);
                Quad(s, p100, p101, p111, p110, Vector3.right);
                if (solid) Solids.Add(new Bounds((min + max) / 2f, max - min));
            }

            /// <summary>Caja de ancho w, fondo d y alto h centrada en x y z, de y0 hacia arriba.</summary>
            public void Block(int s, float w, float d, float y0, float h, bool solid = false, float cx = 0f, float cz = 0f) =>
                Box(s, new Vector3(cx - w / 2f, y0, cz - d / 2f), new Vector3(cx + w / 2f, y0 + h, cz + d / 2f), solid);

            /// <summary>Prisma vertical de planta elíptica (radios en x y en z) entre y0 e y1.</summary>
            public void Prism(int s, Vector3 c, float rx, float rz, float y0, float y1, int sides = 16)
            {
                var ring = new Vector3[sides];
                for (int i = 0; i < sides; i++)
                {
                    float a = i * 2f * Mathf.PI / sides;
                    ring[i] = new Vector3(c.x + rx * Mathf.Sin(a), 0f, c.z + rz * Mathf.Cos(a));
                }
                Vector3 top = new Vector3(c.x, y1, c.z), bottom = new Vector3(c.x, y0, c.z);
                for (int i = 0; i < sides; i++)
                {
                    Vector3 a = ring[i], b = ring[(i + 1) % sides];
                    Vector3 out_ = ((a + b) / 2f - new Vector3(c.x, 0f, c.z));
                    Quad(s, a + Vector3.up * y0, b + Vector3.up * y0, b + Vector3.up * y1, a + Vector3.up * y1, out_);
                    Tri(s, top, a + Vector3.up * y1, b + Vector3.up * y1, Vector3.up);
                    Tri(s, bottom, a + Vector3.up * y0, b + Vector3.up * y0, Vector3.down);
                }
            }

            /// <summary>Corona o sector de corona alrededor de c, entre los rumbos a0 y a1 (0 = +z, 90 = +x), de y0 a y1.</summary>
            public void Ring(int s, Vector3 c, float rIn, float rOut, float a0, float a1, float y0, float y1, int steps = 0)
            {
                bool closed = Mathf.Abs(a1 - a0) >= 359.9f;
                if (steps <= 0) steps = Mathf.Max(2, Mathf.CeilToInt(Mathf.Abs(a1 - a0) / 6f));
                Vector3 P(float r, float deg, float y) => new Vector3(c.x + r * Mathf.Sin(deg * Mathf.Deg2Rad), y, c.z + r * Mathf.Cos(deg * Mathf.Deg2Rad));
                for (int i = 0; i < steps; i++)
                {
                    float u = Mathf.Lerp(a0, a1, i / (float)steps), v = Mathf.Lerp(a0, a1, (i + 1) / (float)steps), m = (u + v) / 2f;
                    Vector3 radial = P(1f, m, 0f) - new Vector3(c.x, 0f, c.z);
                    Quad(s, P(rIn, u, y1), P(rOut, u, y1), P(rOut, v, y1), P(rIn, v, y1), Vector3.up);
                    Quad(s, P(rIn, u, y0), P(rOut, u, y0), P(rOut, v, y0), P(rIn, v, y0), Vector3.down);
                    Quad(s, P(rOut, u, y0), P(rOut, v, y0), P(rOut, v, y1), P(rOut, u, y1), radial);
                    if (rIn > 0.001f) Quad(s, P(rIn, u, y0), P(rIn, v, y0), P(rIn, v, y1), P(rIn, u, y1), -radial);
                }
                if (closed) return;
                Vector3 t0 = P(1f, a0 - 90f, 0f) - new Vector3(c.x, 0f, c.z), t1 = P(1f, a1 + 90f, 0f) - new Vector3(c.x, 0f, c.z);
                if (a1 < a0) { (t0, t1) = (t1, t0); }
                Quad(s, P(rIn, a0, y0), P(rOut, a0, y0), P(rOut, a0, y1), P(rIn, a0, y1), t0);
                Quad(s, P(rIn, a1, y0), P(rOut, a1, y0), P(rOut, a1, y1), P(rIn, a1, y1), t1);
            }

            /// <summary>
            /// Escalera de n peldaños que sube hacia +z: ancho w, fondo d (de z0 a z0 + d), de y0 a y0 + alto. Cada peldaño
            /// es una caja sólida (la cápsula del gato los sube si no pasan de 0,12).
            /// </summary>
            public void Steps(int s, float w, float d, float z0, float y0, float height, int n, bool solid = true, float cx = 0f)
            {
                float tread = d / n, rise = height / n;
                for (int i = 0; i < n; i++)
                    Box(s, new Vector3(cx - w / 2f, y0, z0 + i * tread), new Vector3(cx + w / 2f, y0 + rise * (i + 1), z0 + d), solid);
            }

            /// <summary>
            /// Cuerpo con un hueco de frente (arco, nicho, refugio): jambas, dintel y, si el hueco no lo atraviesa, fondo.
            /// Ancho w, fondo d (centrado en z), alto h desde y0; hueco de openW × openH que entra <paramref name="recess"/> desde el frente.
            /// </summary>
            public void Hollow(int s, float w, float d, float h, float openW, float openH, float recess, bool solid = true, float y0 = 0f, float z0 = 0f)
            {
                float zf = z0 - d / 2f, zb = z0 + d / 2f;
                Box(s, new Vector3(-w / 2f, y0, zf), new Vector3(-openW / 2f, y0 + h, zb), solid);
                Box(s, new Vector3(openW / 2f, y0, zf), new Vector3(w / 2f, y0 + h, zb), solid);
                Box(s, new Vector3(-openW / 2f, y0 + openH, zf), new Vector3(openW / 2f, y0 + h, zb), solid);
                if (recess < d - 0.01f) Box(s, new Vector3(-openW / 2f, y0, zf + recess), new Vector3(openW / 2f, y0 + openH, zb), solid);
            }

            /// <summary>Bulto elipsoidal de pocas caras (copas, matas, rocas), centrado en c con radios r.</summary>
            public void Blob(int s, Vector3 c, Vector3 r, int segments = 8, int rings = 5, float squash = 0f)
            {
                var grid = new Vector3[rings + 1, segments];
                for (int j = 0; j <= rings; j++)
                {
                    float phi = Mathf.PI * j / rings;
                    for (int i = 0; i < segments; i++)
                    {
                        float theta = 2f * Mathf.PI * (i + 0.5f * (j % 2)) / segments;
                        float y = Mathf.Cos(phi);
                        if (y < 0f) y *= 1f - squash;
                        grid[j, i] = c + Vector3.Scale(r, new Vector3(Mathf.Sin(phi) * Mathf.Sin(theta), y, Mathf.Sin(phi) * Mathf.Cos(theta)));
                    }
                }
                for (int j = 0; j < rings; j++)
                    for (int i = 0; i < segments; i++)
                    {
                        Vector3 a = grid[j, i], b = grid[j, (i + 1) % segments], cc = grid[j + 1, (i + 1) % segments], d = grid[j + 1, i];
                        Vector3 mid = (a + b + cc + d) / 4f - c;
                        Tri(s, a, b, cc, mid);
                        Tri(s, a, cc, d, mid);
                    }
            }

            /// <summary>Tubo de seis caras por una polilínea, con tapas: raíces, conductos, barras.</summary>
            public void Tube(int s, float radius, params Vector3[] points)
            {
                const int sides = 6;
                Vector3[] Ring(Vector3 p, Vector3 dir)
                {
                    Vector3 reference = Mathf.Abs(dir.y) < 0.9f ? Vector3.up : Vector3.right;
                    Vector3 u = Vector3.Cross(dir, reference).normalized, v = Vector3.Cross(dir, u).normalized;
                    var ring = new Vector3[sides];
                    for (int i = 0; i < sides; i++)
                    {
                        float a = i * 2f * Mathf.PI / sides;
                        ring[i] = p + (u * Mathf.Cos(a) + v * Mathf.Sin(a)) * radius;
                    }
                    return ring;
                }
                for (int k = 0; k < points.Length - 1; k++)
                {
                    Vector3 a = points[k], b = points[k + 1], dir = (b - a).normalized;
                    if (dir.sqrMagnitude < 1e-8f) continue;
                    Vector3[] ra = Ring(a, dir), rb = Ring(b, dir);
                    for (int i = 0; i < sides; i++)
                    {
                        int j = (i + 1) % sides;
                        Vector3 mid = (ra[i] + ra[j] + rb[i] + rb[j]) / 4f;
                        Vector3 axis = Vector3.Lerp(a, b, 0.5f);
                        Quad(s, ra[i], ra[j], rb[j], rb[i], mid - axis);
                    }
                    if (k == 0) for (int i = 1; i < sides - 1; i++) Tri(s, ra[0], ra[i], ra[i + 1], -dir);
                    if (k == points.Length - 2) for (int i = 1; i < sides - 1; i++) Tri(s, rb[0], rb[i], rb[i + 1], dir);
                }
            }

            public Mesh ToMesh(string name)
            {
                var mesh = new Mesh { name = name };
                if (V.Count > 65000) mesh.indexFormat = IndexFormat.UInt32;
                mesh.SetVertices(V);
                mesh.SetNormals(N);
                mesh.subMeshCount = T.Length;
                for (int i = 0; i < T.Length; i++) mesh.SetTriangles(T[i], i);
                mesh.RecalculateBounds();
                return mesh;
            }
        }

        // ---------- Atajos para el catálogo ----------

        static CPrueba CP(CCol col, System.Action<CMalla> build, params string[] materials) =>
            new CPrueba { Materials = materials, Col = col, Build = build };

        /// <summary>Caja de ancho × alto × fondo con la cara de abajo en <paramref name="bottom"/>.</summary>
        static CPrueba CBoxPiece(string material, float w, float h, float d, float bottom = 0f, CCol col = CCol.Ninguna) =>
            CP(col, m => m.Block(0, w, d, bottom, h), material);

        /// <summary>Tramo de muro del anillo: largo en x, cara de fuera hacia −z, del cimiento a la albardilla, con la albardilla clara.</summary>
        static CPrueba CWallPiece(float length) => CP(CCol.Caja, m =>
        {
            m.Block(0, length, CAnilloGrueso, CCimiento, CPretil - 0.18f - CCimiento);
            m.Block(1, length + 0.02f, CAnilloGrueso + 0.08f, CPretil - 0.18f, 0.18f);
        }, "PiedraAnillo", "SillarClaro");

        /// <summary>Farol de jaula: base, cuatro montantes y tejadillo (el vidrio es otra pieza). Origen en su base, o en su anilla si cuelga.</summary>
        static void CLanternShape(CMalla m, float w, float h, float y0)
        {
            float post = Mathf.Max(0.03f, w * 0.1f), half = w / 2f - post / 2f;
            m.Block(0, w, w, y0, h * 0.1f);
            for (int sx = -1; sx <= 1; sx += 2)
                for (int sz = -1; sz <= 1; sz += 2)
                    m.Block(0, post, post, y0 + h * 0.1f, h * 0.66f, false, sx * half, sz * half);
            m.Block(0, w * 1.12f, w * 1.12f, y0 + h * 0.76f, h * 0.14f);
            m.Block(0, w * 0.6f, w * 0.6f, y0 + h * 0.9f, h * 0.06f);
            m.Block(0, w * 0.2f, w * 0.2f, y0 + h * 0.96f, h * 0.04f);
        }

        /// <summary>
        /// Árbol del kit «vegetación»: su colisión es una cápsula con el radio y el alto del tronco del kit (la copa no estorba). La
        /// pieza de prueba, por si faltara el FBX: tronco y copa en bulto con la caja de la copa del kit (<see cref="CArboles"/>).
        /// </summary>
        static CPrueba CTreePiece(string piece)
        {
            var (trunk, trunkHeight, crown) = CArboles[piece];
            return new CPrueba
            {
                Materials = new[] { "CortezaParda", "HojaBosqueMedia" }, Col = CCol.Capsula, TrunkRadius = trunk, TrunkHeight = trunkHeight,
                Build = m =>
                {
                    m.Prism(0, Vector3.zero, trunk, trunk, -0.2f, crown.min.y + 0.8f, 8);
                    m.Blob(1, crown.center, crown.extents, 10, 6);
                },
            };
        }

        /// <summary>Bulto apoyado en el suelo (matas, rocas, flores): ancho w, alto h, fondo d, medio hundido <paramref name="sink"/>.</summary>
        static CPrueba CBlobPiece(string material, float w, float h, float d, float sink = 0.05f, CCol col = CCol.Ninguna, int segments = 7) =>
            CP(col, m => m.Blob(0, new Vector3(0f, h / 2f - sink, 0f), new Vector3(w / 2f, h / 2f, d / 2f), segments, 4, 0.5f), material);

        static Dictionary<string, CPrueba> corazonCatalog;

        // Catálogo de piezas de prueba (§8 del plano). Medidas: ancho (x) × alto (y) × fondo (z), origen en el centro de su
        // apoyo y frente hacia −z, como las piezas del kit.
        static Dictionary<string, CPrueba> CorazonCatalog => corazonCatalog ??= new Dictionary<string, CPrueba>
        {
            // ---- Kit «anillo» (§8.1) ----
            ["Muro_Tramo_A"] = CWallPiece(2.0f),
            ["Muro_Tramo_B"] = CWallPiece(1.5f),
            ["Muro_Tramo_C"] = CWallPiece(1.0f),
            // El remate acaba libre por +x (escalones rotos en A, sillar de esquina en B); el constructor lo gira para que
            // ese lado dé al hueco (raíces, nicho).
            ["Muro_Remate_A"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.70f, CAnilloGrueso, CCimiento, CPretil - CCimiento - 0.18f);
                m.Box(1, new Vector3(-0.36f, CPretil - 0.18f, -0.315f), new Vector3(0.1f, CPretil, 0.315f));
            }, "PiedraAnillo", "SillarClaro"),
            ["Muro_Remate_B"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.70f, CAnilloGrueso, CCimiento, CPretil - CCimiento - 0.18f);
                m.Block(1, 0.72f, CAnilloGrueso + 0.08f, CPretil - 0.18f, 0.18f);
            }, "PiedraAnillo", "SillarClaro"),
            ["Pilar_Anillo"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.62f, 0.62f, CCimiento, CPilarAlto - 0.10f - CCimiento);
                m.Block(1, 0.68f, 0.68f, CPilarAlto - 0.10f, 0.10f);
            }, "PiedraAnillo", "SillarClaro"),
            // Cuatro peldaños de 0,10 que suben hacia +z (hacia la arena), con dados a los lados que rematan el muro.
            ["Escalinata_Entrada"] = CP(CCol.Partes, m =>
            {
                m.Steps(0, 3.0f, 1.2f, -0.6f, 0f, 0.40f, 4);
                m.Block(1, 0.30f, 1.2f, 0f, 0.55f, true, -1.65f);
                m.Block(1, 0.30f, 1.2f, 0f, 0.55f, true, 1.65f);
            }, "LosaCamino", "PiedraAnillo"),
            // Poste exento dentro del anillo (P02, P09): 0,58 × 0,58 × 0,83, con el farol grande en su cabeza.
            ["Poste_Farol_Bajo"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.58f, 0.58f, -0.05f, CPosteExentoAlto - 0.05f - 0.10f);
                m.Block(1, 0.62f, 0.62f, CPosteExentoAlto - 0.10f, 0.10f);
            }, "PiedraAnillo", "SillarClaro"),
            ["Poste_Farol_Arco"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.55f, 0.55f, -0.05f, 0.27f);
                m.Block(0, 0.45f, 0.45f, 0.22f, 0.78f);
                m.Block(1, 0.52f, 0.52f, 1.0f, 0.10f);
            }, "PiedraAnillo", "SillarClaro"),
            ["Farol"] = CP(CCol.Ninguna, m => CLanternShape(m, 0.30f, 0.50f, 0f), "HierroOscuro"),
            ["Farol_Vidrio"] = new CPrueba { Materials = new[] { "VidrioFarol" }, Build = m => m.Block(0, 0.22f, 0.22f, 0.06f, 0.32f), Shadows = false },
            ["Farol_Grande"] = CP(CCol.Ninguna, m => CLanternShape(m, 0.45f, 0.75f, 0f), "HierroOscuro"),
            ["Farol_Grande_Vidrio"] = new CPrueba { Materials = new[] { "VidrioFarol" }, Build = m => m.Block(0, 0.34f, 0.34f, 0.09f, 0.48f), Shadows = false },
            ["Farol_Colgante"] = CP(CCol.Ninguna, m => CLanternShape(m, 0.18f, 0.45f, -0.45f), "HierroOscuro"),
            ["Farol_Colgante_Vidrio"] = new CPrueba { Materials = new[] { "VidrioFarol" }, Build = m => m.Block(0, 0.13f, 0.13f, -0.40f, 0.28f), Shadows = false },
            // Cuatro peldaños de 0,12 que suben hacia +z, entre dados más altos.
            // Origen al pie, 0,20 por delante de la tabica de abajo; ancho libre de 1,10 entre dados.
            ["Escalera_Sendero"] = CP(CCol.Partes, m =>
            {
                m.Steps(0, 1.1f, 1.4f, -0.2f, 0f, 4 * CContrahuella, 4);
                m.Box(1, new Vector3(-0.72f, 0f, -0.2f), new Vector3(-0.555f, 0.62f, 1.2f), true);
                m.Box(1, new Vector3(0.555f, 0f, -0.2f), new Vector3(0.72f, 0.62f, 1.2f), true);
            }, "LosaCamino", "PiedraAnillo"),
            ["Ruina_Arco_Oeste"] = CP(CCol.Partes, m => m.Hollow(0, 2.4f, 0.8f, 2.2f, 1.2f, 1.4f, 0.8f), "PiedraAnillo"),
            ["Ruina_Arco_Este"] = CP(CCol.Partes, m =>
            {
                m.Box(0, new Vector3(-1.2f, 0f, -0.4f), new Vector3(-0.5f, 1.8f, 0.4f), true);
                m.Box(0, new Vector3(-0.5f, 1.3f, -0.4f), new Vector3(0.3f, 1.8f, 0.4f), true);
                m.Box(0, new Vector3(0.5f, 0f, -0.3f), new Vector3(1.1f, 0.5f, 0.3f), true);
            }, "PiedraAnillo"),
            ["Bloques_A"] = CP(CCol.Caja, m =>
            {
                m.Box(0, new Vector3(-0.5f, -0.05f, -0.4f), new Vector3(-0.02f, 0.42f, 0.4f));
                m.Box(0, new Vector3(0.02f, -0.05f, -0.38f), new Vector3(0.5f, 0.4f, 0.38f));
                m.Box(0, new Vector3(-0.25f, 0.42f, -0.3f), new Vector3(0.25f, 0.88f, 0.3f));
            }, "PiedraAnillo"),
            ["Bloques_B"] = CP(CCol.Caja, m =>
            {
                m.Box(0, new Vector3(-0.4f, -0.05f, -0.3f), new Vector3(0.05f, 0.24f, 0.3f));
                m.Box(0, new Vector3(0.08f, -0.05f, -0.25f), new Vector3(0.4f, 0.22f, 0.25f));
                m.Box(0, new Vector3(-0.25f, 0.24f, -0.2f), new Vector3(0.15f, 0.48f, 0.2f));
            }, "PiedraAnillo"),
            ["Bloques_C"] = CP(CCol.Caja, m =>
            {
                m.Box(0, new Vector3(-0.3f, -0.05f, -0.25f), new Vector3(0.1f, 0.42f, 0.25f));
                m.Box(0, new Vector3(-0.28f, 0.42f, -0.22f), new Vector3(0.08f, 0.92f, 0.22f));
                m.Box(0, new Vector3(0.12f, -0.05f, -0.2f), new Vector3(0.3f, 0.3f, 0.2f));
            }, "PiedraAnillo"),
            ["Losa_A"] = CP(CCol.Ninguna, m => m.Prism(0, Vector3.zero, 0.45f, 0.30f, -0.05f, 0.03f, 6), "LosaCamino"),
            ["Losa_B"] = CP(CCol.Ninguna, m => m.Prism(0, Vector3.zero, 0.35f, 0.275f, -0.05f, 0.03f, 6), "LosaCamino"),
            ["Losa_C"] = CP(CCol.Ninguna, m => m.Prism(0, Vector3.zero, 0.30f, 0.225f, -0.05f, 0.03f, 7), "LosaCamino"),

            // ---- Kit «sello» (§8.2) ----
            ["Sello_Disco"] = CP(CCol.Ninguna, m =>
            {
                m.Prism(0, Vector3.zero, 1.28f, 1.28f, 0f, 0.20f, 32);
                m.Ring(1, Vector3.zero, 1.28f, 1.58f, 0f, 360f, 0f, 0.205f, 32);
            }, "LosaClara", "SillarClaro"),
            ["Sello_Glifo"] = new CPrueba
            {
                Materials = new[] { "GlifoLuz" }, Shadows = false,
                Build = m =>
                {
                    m.Ring(0, Vector3.zero, 0.72f, 0.8f, 0f, 360f, 0f, 0.03f, 32);
                    m.Block(0, 1.45f, 0.07f, 0f, 0.03f);
                    m.Block(0, 0.07f, 1.45f, 0f, 0.03f);
                    m.Ring(0, Vector3.zero, 0.4f, 0.47f, 0f, 360f, 0f, 0.03f, 20);
                },
            },
            // Cuña de 45° alrededor del centro de su grada, mirando a −z (rumbos 157,5–202,5); 0,20 de tabica vista y 0,20 enterrada.
            // Las gradas y el disco no llevan su malla de colisión (dovelas hundidas, juntas y costuras entre cuñas dejaban huecos y
            // celdas de caída): lo que se pisa es un prisma liso por grada que pone BuildCorazonSeal.
            ["Sello_Grada_1"] = CP(CCol.Ninguna, m => m.Ring(0, Vector3.zero, 2.30f, 3.30f, 157.5f, 202.5f, 0f, 0.40f, 8), "SillarClaro"),
            ["Sello_Grada_2"] = CP(CCol.Ninguna, m => m.Ring(0, Vector3.zero, 1.75f, 2.75f, 157.5f, 202.5f, 0f, 0.40f, 8), "SillarClaro"),
            ["Sello_Grada_3"] = CP(CCol.Ninguna, m => m.Ring(0, Vector3.zero, 1.20f, 2.20f, 157.5f, 202.5f, 0f, 0.40f, 8), "SillarClaro"),
            ["Zona_Segura"] = CP(CCol.Malla, m =>
            {
                m.Prism(0, Vector3.zero, 0.61f, 0.61f, -0.10f, CZonaAlto, 20);
                m.Ring(1, Vector3.zero, 0.61f, 0.75f, 0f, 360f, -0.10f, CZonaAlto + 0.004f, 20);
            }, "LosaClara", "SillarClaro"),
            ["Zona_Segura_Glifo"] = new CPrueba
            {
                Materials = new[] { "GlifoLuz" }, Shadows = false,
                Build = m =>
                {
                    m.Ring(0, Vector3.zero, 0.42f, 0.5f, 0f, 360f, 0f, 0.02f, 20);
                    m.Prism(0, Vector3.zero, 0.14f, 0.14f, 0f, 0.02f, 4);
                },
            },
            ["Peana_Farol"] = CBoxPiece("PiedraAnillo", 0.42f, CPeanaAlto + 0.03f, 0.42f, -0.03f, CCol.Caja),
            ["Nicho_Soporte_A"] = CP(CCol.Partes, m => CNicheShape(m, 2.90f, false), "PiedraAnillo", "LosaCamino"),
            ["Nicho_Soporte_B"] = CP(CCol.Partes, m => CNicheShape(m, 2.80f, false), "PiedraAnillo", "LosaCamino"),
            ["Nicho_Soporte_C"] = CP(CCol.Partes, m => CNicheShape(m, 2.40f, true), "PiedraAnillo", "LosaCamino"),
            ["Soporte_Cristal"] = new CPrueba
            {
                Materials = new[] { "CristalLuz", "Bronce" }, Shadows = false,
                Build = m =>
                {
                    m.Block(1, 0.30f, 0.30f, 0f, 0.10f);
                    m.Block(0, 0.16f, 0.16f, 0.10f, 0.90f);
                    m.Block(0, 0.12f, 0.12f, 0.10f, 0.58f, false, -0.20f);
                    m.Block(0, 0.12f, 0.12f, 0.10f, 0.58f, false, 0.20f);
                    m.Block(0, 0.10f, 0.10f, 0.10f, 0.42f, false, -0.34f);
                    m.Block(0, 0.10f, 0.10f, 0.10f, 0.42f, false, 0.34f);
                },
            },
            ["Soporte_Cristal_Roto"] = new CPrueba
            {
                Materials = new[] { "CristalLuz", "Bronce" }, Shadows = false,
                Build = m =>
                {
                    m.Block(1, 0.30f, 0.30f, 0f, 0.10f);
                    m.Block(0, 0.16f, 0.16f, 0.10f, 0.45f);
                    m.Block(0, 0.12f, 0.12f, 0.10f, 0.30f, false, 0.20f);
                    m.Block(0, 0.30f, 0.10f, 0.10f, 0.08f, false, -0.25f, 0.05f);
                },
            },

            // ---- Kit «raíces» (§8.3) ----
            // El arco se atraviesa: dos patas y la copa de raíces por encima de 2,8 m.
            // Dos patas de raíces de 1,1 m (luz libre de 3,0), la copa de raíces de 2,9 a 4,3 m y las raíces tendidas de los pies.
            ["Arco_Raices"] = CP(CCol.Partes, m =>
            {
                m.Box(0, new Vector3(-2.6f, 0f, -0.6f), new Vector3(-1.5f, 3.0f, 0.6f), true);
                m.Box(0, new Vector3(1.5f, 0f, -0.6f), new Vector3(2.6f, 3.0f, 0.6f), true);
                m.Box(0, new Vector3(-2.6f, 2.9f, -0.6f), new Vector3(2.6f, 4.3f, 0.6f), true);
                foreach (float side in new[] { -1f, 1f })
                {
                    m.Tube(1, 0.22f, new Vector3(side * 2.3f, 0.5f, -0.3f), new Vector3(side * 3.2f, 0.1f, -0.9f), new Vector3(side * 3.9f, -0.05f, -1.1f));
                    m.Tube(1, 0.2f, new Vector3(side * 2.2f, 0.5f, 0.3f), new Vector3(side * 3.0f, 0.1f, 0.9f), new Vector3(side * 3.6f, -0.05f, 1.1f));
                }
            }, "CortezaBlanca", "RaizOscura"),
            // Las raíces tendidas miden de 0,45 a 0,6 de alto: estorban al paso, y llevan su malla de colisión.
            ["Raiz_Tendida_A"] = CP(CCol.Malla, m =>
            {
                m.Tube(0, 0.28f, new Vector3(-2.25f, 0.10f, 0f), new Vector3(0f, 0.12f, 0.15f), new Vector3(2.25f, -0.05f, 0f));
                m.Tube(0, 0.14f, new Vector3(0.3f, 0.1f, 0.15f), new Vector3(1.4f, 0f, 0.55f));
            }, "CortezaBlanca"),
            ["Raiz_Tendida_B"] = CP(CCol.Malla, m => m.Tube(0, 0.24f, new Vector3(-1.75f, 0.05f, -0.5f), new Vector3(-0.6f, 0.12f, 0.4f),
                new Vector3(0.6f, 0.12f, -0.4f), new Vector3(1.75f, -0.05f, 0.5f)), "RaizOscura"),
            ["Raiz_Tendida_C"] = CP(CCol.Malla, m => m.Tube(0, 0.25f, new Vector3(-1.5f, 0.12f, 0f), new Vector3(0f, 0.15f, 0.2f), new Vector3(1.5f, -0.05f, 0f)), "CortezaBlanca"),
            // Raíces tendidas sobre el adoquín, a lo largo de x, medio hundidas (de −0,08 a +0,12).
            ["Raiz_Junta_A"] = CP(CCol.Ninguna, m => m.Tube(0, 0.11f, new Vector3(-1.0f, 0.01f, 0f), new Vector3(1.0f, 0.01f, 0f)), "CortezaBlanca"),
            ["Raiz_Junta_B"] = CP(CCol.Ninguna, m => m.Tube(0, 0.11f, new Vector3(-0.9f, 0.01f, -0.2f), new Vector3(0f, 0.01f, 0.08f), new Vector3(0.9f, 0.01f, 0.2f)), "CortezaBlanca"),
            ["Raiz_Junta_C"] = CP(CCol.Ninguna, m =>
            {
                m.Tube(0, 0.11f, new Vector3(-0.6f, 0.01f, 0f), new Vector3(0.05f, 0.01f, 0f));
                m.Tube(0, 0.09f, new Vector3(0.05f, 0.01f, 0f), new Vector3(0.6f, 0.01f, 0.42f));
                m.Tube(0, 0.09f, new Vector3(0.05f, 0.01f, 0f), new Vector3(0.6f, 0.01f, -0.42f));
            }, "CortezaBlanca"),
            // A baja dos gradas a lo largo de x (de arriba, −x, a abajo, +x); B, en una sola grada.
            ["Raiz_Grada_A"] = CP(CCol.Ninguna, m => m.Tube(0, 0.11f, new Vector3(-0.8f, 0.25f, 0f), new Vector3(-0.2f, 0.12f, 0.05f),
                new Vector3(0.2f, 0.02f, -0.05f), new Vector3(0.8f, -0.17f, 0f)), "CortezaBlanca"),
            ["Raiz_Grada_B"] = CP(CCol.Ninguna, m =>
            {
                m.Tube(0, 0.1f, new Vector3(-0.5f, 0.06f, 0f), new Vector3(0.5f, 0.02f, 0.05f));
                m.Tube(0, 0.05f, new Vector3(0.1f, 0.03f, 0.03f), new Vector3(0.45f, 0.01f, 0.28f));
            }, "CortezaBlanca"),
            // Conductos: a lo largo de x, con el eje a 0,20 (de 0,05 a 0,35). B tuerce 20° a la izquierda (+z); C, a la derecha.
            ["Conducto_Tramo_A"] = CP(CCol.Ninguna, m => m.Tube(0, 0.20f, new Vector3(-0.75f, 0.2f, 0f), new Vector3(0.75f, 0.2f, 0f)), "ConductoMorado"),
            ["Conducto_Tramo_B"] = CP(CCol.Ninguna, m => m.Tube(0, 0.20f, new Vector3(-0.75f, 0.2f, -0.13f), new Vector3(0f, 0.2f, 0f), new Vector3(0.75f, 0.2f, 0.13f)), "ConductoMorado"),
            ["Conducto_Tramo_C"] = CP(CCol.Ninguna, m => m.Tube(0, 0.20f, new Vector3(-0.75f, 0.2f, 0.13f), new Vector3(0f, 0.2f, 0f), new Vector3(0.75f, 0.2f, -0.13f)), "ConductoMorado"),
            ["Conducto_Nacimiento"] = CP(CCol.Ninguna, m =>
            {
                m.Tube(0, 0.24f, new Vector3(-0.7f, 0.55f, 0f), new Vector3(0f, 0.3f, 0f), new Vector3(0.7f, 0.2f, 0f));
                m.Blob(0, new Vector3(-0.4f, 0.45f, 0f), new Vector3(0.3f, 0.3f, 0.35f), 6, 4);
            }, "ConductoMorado"),
            ["Conducto_Boca"] = CP(CCol.Ninguna, m =>
            {
                m.Tube(0, 0.18f, new Vector3(-0.4f, 0.2f, 0f), new Vector3(0f, 0.25f, 0f));
                m.Tube(0, 0.06f, new Vector3(0f, 0.25f, 0f), new Vector3(0.4f, 0.55f, 0.15f));
                m.Tube(0, 0.06f, new Vector3(0f, 0.25f, 0f), new Vector3(0.4f, 0.35f, -0.2f));
                m.Tube(0, 0.06f, new Vector3(0f, 0.25f, 0f), new Vector3(0.4f, 0.15f, 0.25f));
            }, "ConductoMorado"),

            // ---- Kit «refugios» (§8.4) ----
            // Media cúpula abierta por delante (−z) sobre un murete curvo con entrada de 1,4 m, y suelo de losas.
            ["Campanario_Nara"] = CP(CCol.Malla, m =>
            {
                m.Ring(0, Vector3.zero, 2.3f, 2.6f, -90f, 90f, 0f, 1.3f, 18);
                for (int k = 0; k < 4; k++)
                {
                    float y0 = 1.3f + k * 0.4f, f = Mathf.Cos((k + 0.5f) * 0.38f);
                    m.Ring(0, Vector3.zero, 2.3f * f - 0.1f, 2.6f * f, -90f, 90f, y0, y0 + 0.4f, 18);
                }
                m.Ring(0, Vector3.zero, 2.3f, 2.6f, 90f, 163.5f, 0f, 0.6f, 8);
                m.Ring(0, Vector3.zero, 2.3f, 2.6f, 196.5f, 270f, 0f, 0.6f, 8);
                m.Prism(1, Vector3.zero, 2.3f, 2.3f, -0.05f, 0.04f, 20);
            }, "PiedraAnillo", "LosaCamino"),
            ["Bastidor_Campanas"] = CP(CCol.Ninguna, m =>
            {
                var tops = new List<Vector3>();
                for (int k = 0; k < 5; k++)
                {
                    float a = (-70f + 35f * k) * Mathf.Deg2Rad;
                    var foot = new Vector3(2.0f * Mathf.Sin(a), 0f, 2.0f * Mathf.Cos(a));
                    m.Block(0, 0.06f, 0.06f, 0f, 2.05f, false, foot.x, foot.z);
                    tops.Add(foot + Vector3.up * 2.0f);
                }
                m.Tube(0, 0.03f, tops.ToArray());
            }, "HierroOscuro"),
            ["Campana_A"] = CP(CCol.Ninguna, m => { m.Prism(0, Vector3.zero, 0.13f, 0.13f, -0.30f, -0.05f, 10); m.Block(0, 0.05f, 0.05f, -0.05f, 0.05f); }, "Bronce"),
            ["Campana_B"] = CP(CCol.Ninguna, m => { m.Prism(0, Vector3.zero, 0.16f, 0.16f, -0.36f, -0.05f, 10); m.Block(0, 0.06f, 0.06f, -0.05f, 0.05f); }, "Bronce"),
            ["Pedestal_Campana"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.6f, 0.6f, 0f, 0.15f);
                m.Block(0, 0.48f, 0.48f, 0.15f, 0.95f);
                m.Block(0, 0.58f, 0.58f, 1.10f, 0.15f);
            }, "PiedraAnillo"),
            ["Campana_Grande"] = CP(CCol.Ninguna, m => { m.Prism(0, Vector3.zero, 0.25f, 0.25f, 0f, 0.5f, 12); m.Prism(0, Vector3.zero, 0.12f, 0.12f, 0.5f, 0.6f, 8); }, "Bronce"),
            ["Refugio_Piedra_A"] = CP(CCol.Partes, m =>
            {
                m.Hollow(0, 2.7f, 2.4f, 1.6f, 1.6f, 1.4f, 2.0f);
                m.Block(1, 2.8f, 2.5f, 1.6f, 0.3f);
            }, "PiedraAnillo", "SillarClaro"),
            ["Refugio_Piedra_B"] = CP(CCol.Partes, m => { m.Hollow(0, 2.4f, 2.0f, 1.45f, 1.2f, 1.3f, 1.6f); m.Block(1, 2.5f, 2.1f, 1.45f, 0.25f); }, "PiedraAnillo", "Tela"),
            ["Refugio_Piedra_C"] = CP(CCol.Partes, m => { m.Hollow(0, 3.0f, 2.2f, 1.55f, 1.6f, 1.3f, 1.8f); m.Block(1, 3.1f, 2.3f, 1.55f, 0.25f); }, "PiedraAnillo", "Madera"),
            ["Jergon"] = CBoxPiece("Tela", 1.2f, 0.35f, 0.6f),
            ["Fardo_Mantas"] = CBoxPiece("Tela", 0.6f, 0.55f, 0.5f),
            ["Tinaja_Planta"] = CP(CCol.Ninguna, m =>
            {
                m.Prism(0, Vector3.zero, 0.22f, 0.22f, 0f, 0.42f, 10);
                m.Blob(1, new Vector3(0f, 0.5f, 0f), new Vector3(0.25f, 0.15f, 0.25f), 7, 3);
            }, "Barro", "HojaBosqueClara"),
            ["Alfombra"] = CBoxPiece("Tela", 1.4f, 0.03f, 1.0f),
            ["Caja_Madera"] = CBoxPiece("Madera", 0.6f, 0.45f, 0.45f, 0f, CCol.Caja),
            ["Valla_A"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.14f, 0.14f, -0.1f, 1.0f, false, -0.9f);
                m.Block(0, 0.14f, 0.14f, -0.1f, 1.0f, false, 0.9f);
                m.Block(0, 1.9f, 0.08f, 0.55f, 0.1f);
            }, "Madera"),
            ["Valla_B"] = CP(CCol.Caja, m =>
            {
                m.Block(0, 0.14f, 0.14f, -0.1f, 1.0f, false, -0.9f);
                m.Block(0, 0.14f, 0.14f, -0.1f, 1.0f, false, 0.9f);
                m.Block(0, 1.9f, 0.08f, 0.62f, 0.09f);
                m.Block(0, 0.9f, 0.08f, 0.28f, 0.09f, false, -0.45f);
            }, "Madera"),

            // ---- Kit «vegetación» (§8.5) ----
            ["Arbol_Bosque_A"] = CTreePiece("Arbol_Bosque_A"),
            ["Arbol_Bosque_B"] = CTreePiece("Arbol_Bosque_B"),
            ["Arbol_Bosque_C"] = CTreePiece("Arbol_Bosque_C"),
            ["Arbol_Fondo_A"] = CTreePiece("Arbol_Fondo_A"),
            ["Arbol_Fondo_B"] = CTreePiece("Arbol_Fondo_B"),
            ["Mata_A"] = CBlobPiece("HojaBosqueClara", 1.0f, 0.75f, 1.0f),
            ["Mata_B"] = CBlobPiece("HojaBosqueClara", 1.3f, 0.6f, 0.9f),
            ["Lavanda_A"] = CBlobPiece("Lavanda", 0.55f, 0.6f, 0.55f, 0.02f),
            ["Lavanda_B"] = CBlobPiece("Lavanda", 0.5f, 0.9f, 0.5f, 0.02f),
            ["Margaritas_A"] = CBlobPiece("FlorBlanca", 0.35f, 0.22f, 0.35f, 0.02f),
            ["Margaritas_B"] = CBlobPiece("FlorBlanca", 0.32f, 0.18f, 0.3f, 0.02f),
            ["Roca_Musgo_A"] = CBlobPiece("Roca", 1.0f, 0.7f, 0.8f, 0.15f, CCol.Caja, 6),
            ["Roca_Musgo_B"] = CBlobPiece("Roca", 1.8f, 1.2f, 1.4f, 0.25f, CCol.Caja, 6),
            ["Roca_Musgo_C"] = CBlobPiece("Roca", 2.5f, 1.6f, 1.9f, 0.3f, CCol.Caja, 6),
            ["Roca_Gris_A"] = CBlobPiece("RocaGris", 1.2f, 0.8f, 1.0f, 0.15f, CCol.Caja, 6),
            ["Roca_Gris_B"] = CBlobPiece("RocaGris", 1.6f, 0.9f, 1.0f, 0.15f, CCol.Caja, 6),
            ["Piedra_Pasadera_A"] = CBlobPiece("Roca", 0.7f, 0.3f, 0.6f, 0.1f, CCol.Ninguna, 7),
            ["Piedra_Pasadera_B"] = CBlobPiece("Roca", 0.8f, 0.28f, 0.45f, 0.1f, CCol.Ninguna, 7),
            ["Nenufares"] = CP(CCol.Ninguna, m => m.Prism(0, Vector3.zero, 0.4f, 0.4f, 0f, 0.02f, 9), "HojaBosqueClara"),
            ["Hierba_Flores_A"] = CBlobPiece("HojaBosqueClara", 0.6f, 0.35f, 0.6f, 0.02f),
            ["Hierba_Flores_B"] = CBlobPiece("HojaBosqueClara", 0.55f, 0.3f, 0.5f, 0.02f),
            ["Musgo_Cojin_A"] = CBlobPiece("Musgo", 0.4f, 0.14f, 0.4f, 0.03f),
            ["Musgo_Cojin_B"] = CBlobPiece("Musgo", 0.8f, 0.14f, 0.35f, 0.03f),

            // ---- Kit «árbol» (§8.6): todas con el origen en el pie del tronco, frente hacia −z ----
            // Su colisión la pone BuildCorazonTree (varias cápsulas que dejan libre el hueco del Conservador).
            ["Corazon_Arbol_Tronco"] = new CPrueba
            {
                Materials = new[] { "CortezaBlanca" }, Col = CCol.Ninguna,
                Build = m =>
                {
                    m.Prism(0, Vector3.zero, 2.2f, 2.2f, -0.2f, 3.4f, 14);
                    m.Prism(0, Vector3.zero, 1.5f, 1.5f, 3.4f, 6.0f, 12);
                    // Contrafuertes que bajan a la arena (sin pisar las gradas, que empiezan 3,3 m al sur del frente).
                    foreach (float a in new[] { 120f, 160f, 200f, 240f, 60f, 300f })
                    {
                        Vector3 dir = new Vector3(Mathf.Sin(a * Mathf.Deg2Rad), 0f, Mathf.Cos(a * Mathf.Deg2Rad));
                        m.Tube(0, 0.45f, dir * 1.6f + Vector3.up * 1.6f, dir * 3.0f + Vector3.up * 0.4f, dir * 4.0f + Vector3.up * 0.05f);
                    }
                    // Brazos casi horizontales desde la cruz, que suben al final dentro de la copa.
                    for (int k = 0; k < 8; k++)
                    {
                        float a = (22.5f + 45f * k) * Mathf.Deg2Rad;
                        Vector3 dir = new Vector3(Mathf.Sin(a) * 1.4f, 0f, Mathf.Cos(a));
                        m.Tube(0, 0.32f, Vector3.up * 3.6f + dir * 1.0f, Vector3.up * 4.4f + dir * 3.5f, Vector3.up * 5.6f + dir * 5.5f);
                    }
                },
            },
            ["Corazon_Arbol_Copa_O"] = CP(CCol.Ninguna, m => CCrownShape(m, -1), "FlorBlanca", "FlorCalida"),
            ["Corazon_Arbol_Copa_C"] = CP(CCol.Ninguna, m => CCrownShape(m, 0), "FlorBlanca", "FlorCalida"),
            ["Corazon_Arbol_Copa_E"] = CP(CCol.Ninguna, m => CCrownShape(m, 1), "FlorBlanca", "FlorCalida"),
            ["Corazon_Arbol_Luz"] = new CPrueba
            {
                Materials = new[] { "ArbolLuz" }, Shadows = false,
                Build = m =>
                {
                    m.Blob(0, new Vector3(0f, 4.4f, -0.8f), new Vector3(1.5f, 1.1f, 1.3f), 8, 5);
                    foreach (var (x, y, z, r) in new[] { (-3.8f, 5.0f, 0f, 1.0f), (3.8f, 5.0f, 0f, 1.0f), (-2.2f, 5.6f, -2.6f, 0.8f), (2.2f, 5.6f, -2.6f, 0.8f), (0f, 6.0f, 2.4f, 0.9f), (-5.5f, 4.6f, -1.2f, 0.7f), (5.5f, 4.6f, -1.2f, 0.7f) })
                        m.Blob(0, new Vector3(x, y, z), new Vector3(r, r * 0.75f, r), 7, 4);
                },
            },
            ["Corazon_Arbol_Grieta"] = new CPrueba
            {
                Materials = new[] { "SaviaLuz" }, Shadows = false,
                Build = m => m.Box(0, new Vector3(-0.85f, 1.8f, -2.24f), new Vector3(-0.4f, 4.1f, -2.08f)),
            },
            ["Corazon_Arbol_Enredadera"] = CP(CCol.Ninguna, m => m.Tube(0, 0.06f, new Vector3(-2.3f, 1.5f, -1.0f), new Vector3(-1.4f, 2.4f, -1.85f),
                new Vector3(-0.2f, 3.2f, -2.26f), new Vector3(1.0f, 3.8f, -2.05f), new Vector3(1.9f, 3.3f, -0.9f)), "RaizOscura"),
            // Raíces gruesas que salen del tronco hacia atrás, pasan por encima del pretil (r 9,5–10,05 del anillo, z local
            // 2,3–2,9) y bajan por fuera. El bloqueo que cierra el anillo lo pone el constructor en esta pieza.
            ["Corazon_Arbol_Raices_Fondo"] = CP(CCol.Ninguna, m =>
            {
                foreach (float x in new[] { -3.8f, -2.2f, -0.6f, 0.9f, 2.4f, 3.9f })
                    m.Tube(0, 0.32f, new Vector3(x * 0.35f, 1.3f, 1.2f), new Vector3(x * 0.8f, 0.85f, 2.4f), new Vector3(x, 0.55f, 3.2f), new Vector3(x * 1.15f, -0.45f, 4.6f));
            }, "CortezaBlanca"),
        };

        /// <summary>
        /// Nicho de un soporte (origen en el centro de la planta del cuerpo, 2,2 × 2,0, frente hacia −z): cuerpo con el
        /// hueco del arco, suelo a 0,36 y tres peldaños de 0,12 delante (z de −1,6 a −1,0). Pasante: el hueco cruza el
        /// cuerpo entero y el lado de atrás (+z) queda a la altura del suelo.
        /// </summary>
        static void CNicheShape(CMalla m, float height, bool through)
        {
            const float w = 2.2f, d = 2.0f, openW = 1.2f, openH = 1.9f;
            const float floor = 3 * CContrahuella;
            m.Hollow(0, w, d, height, openW, openH, through ? d : 1.8f);
            m.Box(1, new Vector3(-openW / 2f, 0f, -d / 2f), new Vector3(openW / 2f, floor, through ? d / 2f : 0.8f), true);
            m.Steps(1, 1.6f, 0.6f, -1.6f, 0f, floor, 3);
        }

        /// <summary>
        /// Copa del árbol (§8.6): parasol de 19,2 × 13 m entre 2,8 m (borde) y 9,6 m (centro), partido en tres por x
        /// (O: x &lt; −3,2; C; E: x &gt; 3,2). Cara de arriba blanca y de abajo cálida.
        /// </summary>
        static void CCrownShape(CMalla m, int part)
        {
            const float A = 9.6f, B = 6.5f, rim = 2.8f, top = 9.6f, under = 4.5f;
            const int rings = 8, segments = 40;
            Vector3 P(float rho, float phi, bool upper)
            {
                float x = A * rho * Mathf.Sin(phi), z = B * rho * Mathf.Cos(phi);
                float y = upper ? rim + (top - rim) * Mathf.Pow(Mathf.Max(0f, 1f - rho * rho), 0.45f) : rim + (under - rim) * (1f - rho * rho);
                return new Vector3(x, y, z);
            }
            bool Mine(Vector3 c) => part < 0 ? c.x < -3.2f : part > 0 ? c.x > 3.2f : c.x >= -3.2f && c.x <= 3.2f;
            for (int j = 0; j < rings; j++)
                for (int i = 0; i < segments; i++)
                {
                    float r0 = j / (float)rings, r1 = (j + 1) / (float)rings;
                    float p0 = i * 2f * Mathf.PI / segments, p1 = (i + 1) * 2f * Mathf.PI / segments;
                    for (int side = 0; side < 2; side++)
                    {
                        bool upper = side == 0;
                        Vector3 a = P(r0, p0, upper), b = P(r1, p0, upper), c = P(r1, p1, upper), d = P(r0, p1, upper);
                        if (!Mine((a + b + c + d) / 4f)) continue;
                        Vector3 outward = upper ? Vector3.up + (a + c) / 2f * 0.02f : Vector3.down;
                        m.Tri(side, a, b, c, outward);
                        m.Tri(side, a, c, d, outward);
                    }
                }
        }
    }
}
