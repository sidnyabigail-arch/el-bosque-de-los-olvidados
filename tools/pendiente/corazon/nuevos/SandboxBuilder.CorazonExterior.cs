using System.Collections.Generic;
using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// El árbol (kit «árbol», §4.7 y §9) y lo que hay fuera del anillo (§4.8): el arco de raíces con sus postes, el
    /// campanario de Nara, el refugio del este, la escalera del sendero, vallas, ruinas, bloques, rocas, flores, las losas
    /// sueltas de los bordes de los caminos y lo que acompaña al arroyo. Cada cosa, una pieza en su sitio: por su píxel y su
    /// cota del plano (y apoyada en el terreno si va en él) y con el giro del plano.
    /// </summary>
    public static partial class SandboxBuilder
    {
        // Lo que ocupa cada cosa colocada fuera (centro y radio): el esparcido de matas y flores lo evita.
        static readonly List<(Vector2 p, float r)> corazonFootprints = new List<(Vector2, float)>();
        static readonly Dictionary<string, Transform> corazonPlaces = new Dictionary<string, Transform>();

        static void CFootprint(Vector3 p, float r) => corazonFootprints.Add((new Vector2(p.x, p.z), r));

        /// <summary>Punto del terreno bajo (x, z) del píxel dibujado a la altura h.</summary>
        static Vector3 COnGround(float px, float py, float h, float sink = 0f)
        {
            Vector3 p = CPx(px, py, h);
            p.y = CGround(p.x, p.z) - sink;
            return p;
        }

        /// <summary>
        /// Hace que una pieza se desvanezca cuando tapa al gato: IsoOccluder y una caja «Ocultación» por encima de la cabeza
        /// de quien pase por debajo (desde <paramref name="bottom"/>, en las coordenadas de la pieza), que es lo que detecta
        /// la cámara. Más baja cortaría el paso.
        /// </summary>
        static void COccluder(GameObject piece, float bottom, float shrink = 0.8f)
        {
            Bounds bounds = piece.GetComponent<MeshFilter>() != null && piece.GetComponent<MeshFilter>().sharedMesh != null
                ? piece.GetComponent<MeshFilter>().sharedMesh.bounds : new Bounds(Vector3.up * 3f, Vector3.one * 4f);
            float top = bounds.max.y;
            if (top - bottom < 0.3f) return;
            piece.AddComponent<IsoOccluder>();
            var box = new GameObject("Ocultación").AddComponent<BoxCollider>();
            box.transform.SetParent(piece.transform, false);
            box.center = new Vector3(bounds.center.x, (top + bottom) / 2f, bounds.center.z);
            box.size = new Vector3(bounds.size.x * shrink, top - bottom, bounds.size.z * shrink);
        }

        /// <summary>
        /// Como <see cref="COccluder"/>, con la caja que da el kit (copa de un árbol, corona del arco), en las coordenadas de la pieza.
        /// Con <paramref name="onlyProbe"/>, solo la caja oculta la pieza: no las colisiones de sus patas, que el gato roza al pasar
        /// por debajo sin que le tapen (arco de raíces, 2026-11-25); <paramref name="more"/> son más cajas de sonda en el mismo objeto.
        /// </summary>
        static void COccluderBox(GameObject piece, Bounds box, bool onlyProbe = false, params Bounds[] more)
        {
            var occluder = piece.AddComponent<IsoOccluder>();
            var probe = new GameObject("Ocultación").AddComponent<BoxCollider>();
            probe.transform.SetParent(piece.transform, false);
            probe.center = box.center;
            probe.size = box.size;
            var probes = new List<Collider> { probe };
            foreach (Bounds extra in more)
            {
                var other = probe.gameObject.AddComponent<BoxCollider>();
                other.center = extra.center;
                other.size = extra.size;
                probes.Add(other);
            }
            if (onlyProbe) occluder.Configure(new IsoOccluder[0], probes.ToArray());
        }

        /// <summary>
        /// Raíz tendida del kit «raíces» (extremo grueso en su −x, punta hundida en su +x) desde <paramref name="thick"/> hacia
        /// <paramref name="toward"/>, apoyada en el suelo: el giro la pone a lo largo de esa recta y la inclina con la pendiente
        /// entre sus dos puntas (en el montículo de detrás del árbol el suelo sube). Medio largo: A 2,25, B 1,75, C 1,50.
        /// </summary>
        static GameObject CRootOnGround(string piece, Transform parent, Vector2 thick, Vector2 toward, float sink = 0.04f)
        {
            float half = piece.EndsWith("_A") ? 2.25f : piece.EndsWith("_B") ? 1.75f : 1.50f;
            Vector2 dir = (toward - thick).normalized;
            Vector2 a = thick, b = thick + dir * 2f * half, c = thick + dir * half;
            float ya = CFloorAt(a.x, a.y), yb = CFloorAt(b.x, b.y);
            float slope = (yb - ya) / (2f * half), pitch = Mathf.Atan(slope) * Mathf.Rad2Deg;
            // A lo largo de la pieza, que ningún tramo quede más hundido que en su sitio: con las lomas del montículo, una raíz
            // inclinada solo por sus puntas se metía entera bajo tierra y asomaba un muñón.
            float y = float.MinValue;
            for (int k = 0; k <= 6; k++)
            {
                float u = Mathf.Lerp(-half, half, k / 6f);
                Vector2 q = c + dir * u;
                y = Mathf.Max(y, CFloorAt(q.x, q.y) - u * slope);
            }
            y -= sink;
            GameObject go = CKit(piece, parent, new Vector3(c.x, y, c.y), CYawX(new Vector3(dir.x, 0f, dir.y)));
            // Inclinada sobre su propio z (la pieza corre por su x): la punta baja o sube con el suelo.
            go.transform.localRotation *= Quaternion.Euler(0f, 0f, pitch);
            CFootprint(new Vector3(c.x, 0f, c.y), half);
            CFootprint(new Vector3(a.x + dir.x * half * 0.4f, 0f, a.y + dir.y * half * 0.4f), half * 0.7f);
            CFootprint(new Vector3(b.x - dir.x * half * 0.4f, 0f, b.y - dir.y * half * 0.4f), half * 0.7f);
            return go;
        }

        /// <summary>Altura de lo que se pisa en (x, z): dentro del anillo, la arena o la grada; fuera, el terreno.</summary>
        static float CFloorAt(float x, float z) => x * x + z * z < CAnilloDentro * CAnilloDentro ? CArenaFloor(x, z) : CGround(x, z);

        /// <summary>Rampa invisible sobre una escalera, hija de la pieza (la colisión va con lo que se ve).</summary>
        static void CRamp(Transform piece, Vector3 foot, Vector3 top, float width)
        {
            Vector3 forward = (top - foot).normalized;
            Vector3 right = Vector3.Cross(Vector3.up, forward).normalized;
            Vector3 normal = Vector3.Cross(forward, right);
            var go = new GameObject("Rampa (colisión)");
            go.transform.SetParent(piece, true);
            go.transform.SetPositionAndRotation((foot + top) / 2f - normal * 0.1f, Quaternion.LookRotation(forward, normal));
            go.AddComponent<BoxCollider>().size = new Vector3(width, 0.2f, Vector3.Distance(foot, top) + 0.1f);
        }

        // ---------- El árbol ----------

        static void BuildCorazonTree(Transform world)
        {
            Transform tree = Group("Árbol del Corazón Blanco", world);
            tree.localPosition = CArbolPie;
            // El tronco se desvanece si el gato queda detrás. Su colisión son cinco cápsulas que rodean el hueco del Conservador
            // ([encaje] del kit «árbol»: x 0,68…2,52, z −3,35…−1,35, suelo a 0,25) sin entrar en él: el núcleo, el dorso, el
            // contrafuerte de la izquierda y las dos jambas. Una sola cápsula de r 2,3 se comía el hueco entero.
            // Árbol v4, ronda 3 ([encaje] «tronco a 1,3 m»: x −3,17…+2,94, z −3,15…+2,29): la columna va en x −0,45 con 1,8 m de
            // radio, el dorso llega a z +2,3 y el contrafuerte de la izquierda, a x −3,2.
            GameObject trunk = CKit("Corazon_Arbol_Tronco", tree, Vector3.zero);
            trunk.AddComponent<IsoOccluder>();
            // Seis más (2026-11-25b), medidas en planta con la corteza que pasa de 0,45 m donde el gato cabía: el rincón entre la jamba
            // izquierda del hueco y el contrafuerte (x −0,6…−0,1, z −2,8…−2,0, corteza de más de 0,9 m) y sus raíces de delante, el
            // costado oeste (hasta x −3,6), la espalda del hueco por el este (x 1,1…3,1, z −1,1…−0,3), el costado este y la jamba derecha.
            // Ahí el gato se metía en el tronco y no se veía (vista «junto al hueco» de la prueba en Play): no lo arregla ninguna ocultación.
            foreach (var (cx, cz, r) in new[] { (-0.45f, 0.1f, 1.8f), (1.2f, 0.9f, 1.3f), (-1.75f, -1.55f, 1.25f), (3.0f, -1.9f, 0.45f), (0.25f, -2.4f, 0.4f),
                                                (-0.40f, -2.35f, 0.45f), (-0.95f, -2.55f, 0.35f), (-2.75f, 0.65f, 0.85f), (2.1f, -0.75f, 0.9f), (2.9f, 0.4f, 0.6f), (3.15f, -2.5f, 0.35f) })
            {
                var capsule = trunk.AddComponent<CapsuleCollider>();
                capsule.center = new Vector3(cx, 2.3f, cz);
                capsule.radius = r;
                capsule.height = 4.6f;
            }
            // El suelo del hueco, a 0,25: el gato no lo sube (escalón de 0,12) y no se hunde en él; es el sitio del Conservador.
            var hollow = trunk.AddComponent<BoxCollider>();
            hollow.center = new Vector3(1.60f, 0.075f, -2.35f);
            hollow.size = new Vector3(1.84f, 0.35f, 2.0f);
            // La copa, en tres partes; cada una se desvanece por su cuenta, con la sonda por encima de 1,95 (el disco del sello
            // está a 0,80, y 1,15 m más arriba ya no corta el paso).
            foreach (string part in new[] { "Corazon_Arbol_Copa_O", "Corazon_Arbol_Copa_C", "Corazon_Arbol_Copa_E" })
                COccluder(CKit(part, tree, Vector3.zero), 1.95f);
            CKit("Corazon_Arbol_Luz", tree, Vector3.zero, shadows: false);
            CKit("Corazon_Arbol_Grieta", tree, Vector3.zero, shadows: false);
            CKit("Corazon_Arbol_Enredadera", tree, Vector3.zero);
            GameObject roots = CKit("Corazon_Arbol_Raices_Fondo", tree, Vector3.zero);
            // Las raíces del fondo cierran el anillo entre los rumbos 336 y 26 (el muro no sigue): bloqueo por dentro, a r 9,45,
            // en la propia pieza. Cajas alineadas con la pieza, una por tramo de 6°, que se solapan en sus puntas.
            for (float rumbo = CMuroFinOeste - 2f; rumbo < CMuroFinEste + 360f + 2f; rumbo += 6f)
            {
                Vector3 a = CPolar(rumbo, CAnilloDentro - 0.05f) - CArbolPie, b = CPolar(rumbo + 6f, CAnilloDentro - 0.05f) - CArbolPie;
                var block = roots.AddComponent<BoxCollider>();
                block.center = new Vector3((a.x + b.x) / 2f, 0.7f, (a.z + b.z) / 2f);
                block.size = new Vector3(Mathf.Abs(b.x - a.x) + 0.3f, 1.8f, Mathf.Abs(b.z - a.z) + 0.5f);
            }
        }

        /// <summary>
        /// Qué se oculta del árbol cuando tapa al gato (2026-11-25). Va por nombre de pieza, así que sirve aunque se rehaga el kit, y
        /// se monta al final, con las motas y los pétalos ya puestos.
        /// - Cada parte de la copa (O, C, E) se oculta por su sonda, como antes.
        /// - El tronco, por una sonda propia y no por sus cápsulas de bloqueo: el gato las rozaba delante del hueco y el tronco se
        ///   ocultaba sin taparle (vista 10 de la prueba en Play). La sonda son columnas de 1 m con lo que el tronco tiene por encima
        ///   de 1,95 m (más arriba de la cabeza de quien pase por debajo) y una caja 0,25 m dentro de cada cápsula, que el barrido de
        ///   la cámara (0,35 de radio desde el centro del gato, que mide 0,18) no alcanza al rozarla.
        /// - Lo que va unido se oculta con su grupo, para que nada quede flotando: con cualquier parte de la copa, la luz interior (va
        ///   dentro de las tres); con la del centro, además, las motas de debajo de la copa y los pétalos; con el tronco, la grieta, la
        ///   enredadera, las motas del tronco y las tres partes de la copa, que cuelgan de sus ramas.
        /// - No se ocultan las raíces del fondo (van por el suelo, detrás del gato) ni las luces: lo oculto sigue dando sombra y la
        ///   arena queda alumbrada igual.
        /// </summary>
        static void CTreeOcclusion(Transform world)
        {
            Transform tree = world.Find("Árbol del Corazón Blanco");
            if (tree == null) return;
            Transform Piece(string name)
            {
                Transform t = tree.Find(name);
                if (t == null) Debug.LogWarning($"[El Bosque] Corazón Blanco: falta {name} para la ocultación del árbol");
                return t;
            }
            Transform Effect(string name)
            {
                foreach (Transform t in world.GetComponentsInChildren<Transform>(true))
                    if (t.name == name) return t;
                Debug.LogWarning($"[El Bosque] Corazón Blanco: falta «{name}» para la ocultación del árbol");
                return null;
            }
            IsoOccluder Occ(Transform t)
            {
                if (t == null) return null;
                var o = t.GetComponent<IsoOccluder>();
                return o != null ? o : t.gameObject.AddComponent<IsoOccluder>();
            }
            Collider[] Probes(Transform piece)
            {
                var list = new List<Collider>();
                if (piece != null)
                    foreach (Collider c in piece.GetComponentsInChildren<Collider>(true))
                        if (c.gameObject.name == "Ocultación") list.Add(c);
                return list.ToArray();
            }
            IsoOccluder[] Some(params IsoOccluder[] groups) => System.Array.FindAll(groups, g => g != null);

            // Sonda del tronco: columnas de 1 m de lo que pasa de 1,95 m; las seguidas de una fila se juntan mientras su punto más bajo
            // sea parecido (±0,6 m). Con el árbol v4: 52 cajas, y un barrido cruza 8 como mucho (el OcclusionFader guarda 32).
            Transform trunk = Piece("Corazon_Arbol_Tronco");
            int boxes = 0;
            if (trunk != null && trunk.GetComponent<MeshFilter>() != null)
            {
                var probe = new GameObject("Ocultación");
                probe.transform.SetParent(trunk, false);
                const float cell = 1f, above = 1.95f, inset = 0.25f;
                var columns = new SortedDictionary<(int z, int x), Vector2>();
                foreach (Vector3 v in trunk.GetComponent<MeshFilter>().sharedMesh.vertices)
                {
                    if (v.y < above) continue;
                    var key = (Mathf.FloorToInt(v.z / cell), Mathf.FloorToInt(v.x / cell));
                    columns[key] = columns.TryGetValue(key, out Vector2 r) ? new Vector2(Mathf.Min(r.x, v.y), Mathf.Max(r.y, v.y)) : new Vector2(v.y, v.y);
                }
                int row = int.MinValue, x0 = 0, x1 = 0;
                float lo = 0f, hi = 0f;
                void Flush()
                {
                    if (row == int.MinValue) return;
                    var box = probe.AddComponent<BoxCollider>();
                    box.center = new Vector3((x0 + x1 + 1) * cell / 2f, (lo + hi) / 2f, (row + 0.5f) * cell);
                    box.size = new Vector3((x1 - x0 + 1) * cell, Mathf.Max(0.1f, hi - lo), cell);
                    boxes++;
                }
                foreach (var pair in columns)
                {
                    (int z, int x) = pair.Key;
                    Vector2 r = pair.Value;
                    if (z == row && x == x1 + 1 && Mathf.Abs(r.x - lo) < 0.6f) { x1 = x; lo = Mathf.Min(lo, r.x); hi = Mathf.Max(hi, r.y); continue; }
                    Flush();
                    row = z; x0 = x1 = x; lo = r.x; hi = r.y;
                }
                Flush();
                foreach (CapsuleCollider capsule in trunk.GetComponents<CapsuleCollider>())
                {
                    float half = (capsule.radius - inset) / Mathf.Sqrt(2f);
                    if (half < 0.05f) continue;
                    float bottom = 0.3f, top = capsule.center.y + capsule.height / 2f;
                    var box = probe.AddComponent<BoxCollider>();
                    box.center = new Vector3(capsule.center.x, (bottom + top) / 2f, capsule.center.z);
                    box.size = new Vector3(2f * half, top - bottom, 2f * half);
                    boxes++;
                }
            }

            IsoOccluder copaO = Occ(Piece("Corazon_Arbol_Copa_O")), copaC = Occ(Piece("Corazon_Arbol_Copa_C")), copaE = Occ(Piece("Corazon_Arbol_Copa_E"));
            IsoOccluder trunkGroup = Occ(trunk);
            IsoOccluder light = Occ(Piece("Corazon_Arbol_Luz")), crack = Occ(Piece("Corazon_Arbol_Grieta")), vine = Occ(Piece("Corazon_Arbol_Enredadera"));
            IsoOccluder trunkMotes = Occ(Effect("Motas del tronco")), crownMotes = Occ(Effect("Motas bajo la copa"));
            IsoOccluder petals1 = Occ(Effect("Pétalos que caen 1")), petals2 = Occ(Effect("Pétalos que caen 2"));
            // La luz interior va unida a las tres partes (asoma por la O y la E, no solo por la del centro): con cualquiera oculta, se oculta.
            if (copaO != null) copaO.Configure(Some(light), Probes(copaO.transform));
            if (copaE != null) copaE.Configure(Some(light), Probes(copaE.transform));
            if (copaC != null) copaC.Configure(Some(light, crownMotes, petals1, petals2), Probes(copaC.transform));
            if (trunkGroup != null) trunkGroup.Configure(Some(crack, vine, trunkMotes, copaO, copaC, copaE), Probes(trunk));
            Debug.Log($"[El Bosque] Corazón Blanco, ocultación del árbol: tronco con sonda propia de {boxes} cajas (no sus cápsulas) y con él la " +
                      "grieta, la enredadera, sus motas y la copa; cada parte de la copa por su caja y con ella la luz interior, y con la del " +
                      "centro las motas de la copa y los pétalos. Las raíces del fondo y las luces no se ocultan.");
        }

        // ---------- Fuera del anillo ----------

        static void BuildCorazonOutside(Transform world)
        {
            corazonFootprints.Clear();
            corazonPlaces.Clear();
            Transform outside = Group("Fuera del anillo", world);
            var random = new System.Random(6151);
            float R(float a, float b) => a + (float)random.NextDouble() * (b - a);

            // ---- Arco de raíces de la entrada, con sus dos postes de farol delante.
            Vector3 arch = CPx(CArcoPixel.x, CArcoPixel.y, CFuera);
            GameObject arco = CKit("Arco_Raices", outside, arch, 0f);
            // Con el gato en el antepatio, el arco queda entre él y la cámara: se desvanece. La sonda es su corona ([encaje] del kit
            // «raíces», ronda 2: de 2,85 a 4,08 con las flores, sobre las patas de x ±1,30 a ±2,40); el paso libre llega a 2,49 y no lo corta.
            // Solo la corona y una caja dentro de cada pata (0,4–2,2 m, a 0,2 m o más de su corteza, donde el barrido de la cámara no
            // llega al rozarla): pasando por debajo no tapa al gato desde la cámara de juego (35°), y al rozar una pata se ocultaba;
            // justo detrás de una pata sí lo tapa (7 y 8 de 9 rayos) y se oculta.
            COccluderBox(arco, CCaja(-2.5f, 2.5f, 2.6f, 4.15f, -1.0f, 1.0f), true,
                CCaja(-2.9f, -1.5f, 0.4f, 2.2f, -0.05f, 0.55f), CCaja(1.5f, 3.0f, 0.4f, 2.2f, -0.05f, 0.55f));
            CFootprint(arch + Vector3.left * 2.6f, 1.6f);
            CFootprint(arch + Vector3.right * 2.6f, 1.6f);
            // Las dos raíces oscuras aéreas: la de la izquierda se hunde en (−6,30, +1,72) del arco y la de la derecha en (+5,48, −0,40).
            CFootprint(arch + new Vector3(-4.6f, 0f, 1.2f), 1.5f);
            CFootprint(arch + new Vector3(4.2f, 0f, -0.3f), 1.2f);
            // Sus dos postes con farol, en el sitio que les deja el arco (encaje: a 3 cm de sus píxeles pintados).
            for (int k = 0; k < CArcoPostes.Length; k++)
            {
                Transform post = Group(k == 0 ? "Poste del arco (izquierdo)" : "Poste del arco (derecho)", outside);
                post.SetLocalPositionAndRotation(arch + CArcoPostes[k], Quaternion.identity);
                CKit("Poste_Farol_Arco", post, Vector3.zero);
                GameObject lantern = CKit("Farol_Grande", post, new Vector3(0f, 1.10f, 0f));
                CKit("Farol_Grande_Vidrio", post, new Vector3(0f, 1.10f, 0f));
                corazonLanterns.Add((lantern.transform, "Farol_Grande"));
                CFootprint(post.localPosition, 0.5f);
            }

            // ---- Campanario de Nara (encaje del kit «refugios»): la concha abierta al sur sobre el murete en media elipse, el
            // bastidor con sus cinco campanas, el pedestal girado con la campana grande y el farolillo de la clave. Todo en las
            // coordenadas del campanario (giro 0).
            Transform bell = Group("Campanario de Nara", outside);
            bell.SetLocalPositionAndRotation(CPx(CCampanarioPixel.x, CCampanarioPixel.y, CFuera), Quaternion.Euler(0f, CCampanarioGiro, 0f));
            corazonPlaces["Campanario"] = bell;
            CKit("Campanario_Nara", bell, Vector3.zero);
            CKit("Bastidor_Campanas", bell, CBastidorLocal);
            foreach (var (piece, at) in CCampanas) CKit(piece, bell, at, R(-6f, 6f));
            CKit("Pedestal_Campana", bell, CPedestalLocal, CPedestalGiro);
            CKit("Campana_Grande", bell, CCampanaGrandeLocal, CPedestalGiro);
            GameObject bellLantern = CKit("Farol_Colgante", bell, CCampanarioFarol);
            CKit("Farol_Colgante_Vidrio", bell, CCampanarioFarol);
            corazonLanterns.Add((bellLantern.transform, "Farol_Colgante"));
            CFootprint(bell.localPosition, 2.9f);

            // ---- Refugio de piedra del este: el píxel es el de su frente; el origen queda 0,90 m detrás (giro −10). El mobiliario,
            // en las coordenadas del refugio (encaje del kit «refugios»); la alfombra, en el umbral, medio fuera.
            Vector3 front = CPx(CRefugioFrentePixel.x, CRefugioFrentePixel.y, CFuera);
            Quaternion turn = Quaternion.Euler(0f, CRefugioGiro, 0f);
            Transform shelter = Group("Refugio del este", outside);
            shelter.SetLocalPositionAndRotation(front + turn * new Vector3(0f, 0f, CRefugioFrente), turn);
            corazonPlaces["Refugio"] = shelter;
            CKit("Refugio_Piedra_A", shelter, Vector3.zero);
            foreach (var (piece, at, giro) in CRefugioMuebles) CKit(piece, shelter, at, giro);
            GameObject shelterLantern = CKit("Farol_Colgante", shelter, CRefugioFarol);
            CKit("Farol_Colgante_Vidrio", shelter, CRefugioFarol);
            corazonLanterns.Add((shelterLantern.transform, "Farol_Colgante"));
            CFootprint(shelter.localPosition, 2.0f);

            // ---- Raíces tendidas al pie del arco, del árbol y de los nichos (§7).
            Transform tendidas = Group("Raíces tendidas", outside);
            foreach (var (name, piece, thick, tip) in CRaicesTendidas)
                CRootOnGround(piece, tendidas, thick, tip).name = $"{piece} ({name})";

            // ---- Escalera del sendero del este (cuatro peldaños de 0,12) con su rampa invisible.
            GameObject stairs = CKit("Escalera_Sendero", outside, CEscaleraSendero, CEscaleraSenderoGiro);
            Quaternion stairTurn = Quaternion.Euler(0f, CEscaleraSenderoGiro, 0f);
            CRamp(stairs.transform, CEscaleraSendero + stairTurn * new Vector3(0f, 0f, -0.35f),
                CEscaleraSendero + stairTurn * new Vector3(0f, 0f, 0.8f) + Vector3.up * (CSenderoAlto - CFuera), 1.1f);
            CFootprint(CEscaleraSendero + stairTurn * new Vector3(0f, 0f, 0.5f), 1.0f);

            // ---- Ruinas: la del este, hundida entre matas; la del oeste, sobre el agua del arroyo.
            Vector3 ruinEast = COnGround(CRuinaEstePixel.x, CRuinaEstePixel.y, CFuera, 0.05f);
            CKit("Ruina_Arco_Este", outside, ruinEast, CRuinasGiro);
            CFootprint(ruinEast, 1.4f);
            Vector3 ruinWest = CPx(CRuinaOestePixel.x, CRuinaOestePixel.y, -1.15f);   // a la cota de la poza 3 (saltos de 0,25)
            CKit("Ruina_Arco_Oeste", outside, ruinWest, CRuinasGiro);
            CFootprint(ruinWest, 1.4f);

            // ---- Piezas sueltas por su píxel (§4.8): vallas, barandillas, bloques (traen su cojín de musgo), rocas, lavanda.
            Transform loose = Group("Piezas sueltas", outside);
            foreach (var (name, piece, px, py, h, giro) in CSitios)
            {
                if (piece == "Poste_Farol_Arco" || piece.StartsWith("Arbol")) continue;
                bool rock = piece.StartsWith("Roca");
                // Las rocas del kit llegan hasta y ≈ −0,20 por debajo de su origen: van con el origen en el suelo.
                Vector3 at = COnGround(px, py, h, 0.02f);
                // Al este (el bancal del sendero, a +0,08, y el claro del refugio): donde el rayo de la pintura toca el suelo, y fuera de
                // la cinta. Con CPx a −0,40 caían 1,3 m más al norte que lo pintado, y dos rocas y un montón de bloques encima del sendero.
                if (px > 1000f && !piece.StartsWith("Valla"))
                {
                    at = CPixelSuelo(px, py);
                    if (CApartaDeCaminos(ref at, CRadioSuelo(piece) + 0.15f)) at.y = CGround(at.x, at.z);
                    at.y -= 0.02f;
                }
                GameObject go = CKit(piece, loose, at, giro);
                go.name = $"{piece} ({name})";
                CFootprint(at, piece.StartsWith("Valla") ? 1.0f : rock ? 0.9f : 0.6f);
            }

            // ---- Vallas del sendero del este, por los dos postes pintados de cada tramo (CVallasSendero).
            foreach (var (name, piece, px0, py0, px1, py1) in CVallasSendero)
            {
                Vector3 a = CPixelSuelo(px0, py0), b = CPixelSuelo(px1, py1);
                // Que ningún poste pise la cinta: se aparta el tramo entero lo que haga falta para el poste que más la pisa.
                for (int pass = 0; pass < 2; pass++)
                {
                    Vector3 qa = a, qb = b;
                    CApartaDeCaminos(ref qa, 0.15f);
                    CApartaDeCaminos(ref qb, 0.15f);
                    Vector3 shift = (qa - a).sqrMagnitude > (qb - b).sqrMagnitude ? qa - a : qb - b;
                    shift.y = 0f;
                    a += shift;
                    b += shift;
                }
                Vector3 dir = CFlat(b - a), mid = (a + b) / 2f;
                float yaw = CYawX(dir);
                // El travesaño va por la cara −z de la pieza: hacia el sendero.
                Vector3 toPath = CHaciaCamino(mid);
                if (Vector3.Dot(Quaternion.Euler(0f, yaw, 0f) * Vector3.back, toPath) < 0f) yaw += 180f;
                // A la cota del poste más bajo: ninguno flota.
                mid.y = Mathf.Min(CGround(a.x, a.z), CGround(b.x, b.z)) - 0.02f;
                GameObject fence = CKit(piece, loose, mid, yaw);
                fence.name = $"{piece} ({name})";
                CFootprint(mid, 1.0f);
                float painted = new Vector2(b.x - a.x, b.z - a.z).magnitude, span = piece == "Valla_B" ? 1.46f : 1.40f;
                if (Mathf.Abs(painted - span) > 0.45f)
                    Debug.Log($"[El Bosque] Corazón Blanco: {name} mide {painted:0.00} m entre los postes pintados y la pieza, {span:0.00}");
            }

            BuildCorazonPathEdges(outside, random);
            BuildCorazonArroyoOrillas(outside, random);   // labios, espuma, peñas, pasaderas y nenúfares (CorazonArroyo)
            BuildCorazonPlants(outside, random);

            // Ninguna planta metida en un bloque, una peña, un poste, el refugio o las raíces del arco.
            int moved = 0, removed = 0;
            foreach (string group in new[] { "Matas y flores", "Orillas del arroyo/Plantas de las orillas" })
            {
                Transform t = outside.Find(group);
                if (t == null) continue;
                var (m, r) = CPlantasFueraDeSolidos(t);
                moved += m;
                removed += r;
            }
            Debug.Log($"[El Bosque] Corazón Blanco, plantas de fuera sacadas de lo sólido: {moved} apartadas, {removed} quitadas");
        }

        /// <summary>Altura de la malla de suelo (terreno, lecho, caminos, sectores) bajo p, por la física; NaN si no hay.</summary>
        static float CSueloReal(Vector3 p)
        {
            float best = float.NaN;
            foreach (RaycastHit h in Physics.RaycastAll(new Vector3(p.x, p.y + 4f, p.z), Vector3.down, 12f))
            {
                string n = h.collider.gameObject.name;
                bool ground = n.StartsWith("Corazon_Terreno") || n.StartsWith("Corazon_Arroyo_Lecho") || n.StartsWith("Corazon_Caminos") || n.StartsWith("Corazon_Sector");
                if (ground && (float.IsNaN(best) || h.point.y > best)) best = h.point.y;
            }
            return best;
        }

        /// <summary>¿Es una planta sin colisión de las que se reparten por el suelo?</summary>
        static bool CEsPlanta(string name) =>
            name.StartsWith("Mata_") || name.StartsWith("Lavanda_") || name.StartsWith("Margaritas_") || name.StartsWith("Hierba_Flores") || name.StartsWith("Musgo_Cojin");

        /// <summary>¿Es una colisión en la que no debe meterse una planta? No lo son el suelo, las sondas de ocultación ni el límite.</summary>
        static bool CSolido(Collider c, Transform self)
        {
            if (c.isTrigger || c.transform.IsChildOf(self)) return false;
            string n = c.gameObject.name;
            return !(n.StartsWith("Corazon_Terreno") || n.StartsWith("Corazon_Arroyo") || n.StartsWith("Corazon_Caminos") || n.StartsWith("Corazon_Sector") ||
                     n == "Ocultación" || n == "Límite" || n == "Sonda de plantas");
        }

        /// <summary>
        /// Saca de lo sólido las plantas de un grupo. En la vuelta a pie del 2026-11-25 había 173 metidas en bloques, peñas, postes,
        /// el refugio y las raíces del arco: el reparto evita las huellas (círculos), pero un bloque o una raíz no son círculos. Con la
        /// física del Editor se mira si el medio de su caja se mete en una colisión que no es suelo; si es así se aparta en planta lo
        /// que da la penetración, hasta tres veces y 0,9 m como mucho, sobre el suelo que se ve; si no cabe, se quita.
        /// </summary>
        static (int moved, int removed) CPlantasFueraDeSolidos(Transform group)
        {
            Physics.SyncTransforms();
            var probe = new GameObject("Sonda de plantas").AddComponent<SphereCollider>();
            int moved = 0;
            var gone = new List<GameObject>();
            foreach (Transform c in group)
            {
                if (!CEsPlanta(c.name)) continue;
                var mf = c.GetComponent<MeshFilter>();
                if (mf == null || mf.sharedMesh == null) continue;
                Bounds b = mf.sharedMesh.bounds;
                probe.radius = Mathf.Max(0.08f, Mathf.Min(b.extents.x, b.extents.z) * 0.5f);
                // Asentada en la malla que se ve (la del terreno va en rejilla de 0,6 m y no es exactamente CGround).
                float real = CSueloReal(c.position);
                if (!float.IsNaN(real) && Mathf.Abs(c.position.y + 0.02f - real) > 0.04f) c.position = new Vector3(c.position.x, real - 0.02f, c.position.z);
                Vector3 start = c.position;
                bool free = false;
                for (int k = 0; k < 4; k++)
                {
                    Vector3 center = c.TransformPoint(new Vector3(b.center.x, b.min.y + b.size.y * 0.5f, b.center.z));
                    probe.transform.position = center;
                    Vector3 push = Vector3.zero;
                    foreach (Collider col in Physics.OverlapSphere(center, probe.radius))
                    {
                        if (!CSolido(col, c)) continue;
                        if (Physics.ComputePenetration(probe, center, Quaternion.identity, col, col.transform.position, col.transform.rotation, out Vector3 dir, out float dist))
                            push += CFlat(dir) * (dist + 0.05f);
                        else
                            push += CFlat(center - col.bounds.center) * 0.25f;
                    }
                    if (push == Vector3.zero)
                    {
                        free = true;
                        break;
                    }
                    Vector3 p = c.position + push;
                    if (k == 3 || new Vector2(p.x - start.x, p.z - start.z).magnitude > 0.9f) break;
                    float under = CSueloReal(p);
                    p.y = (float.IsNaN(under) ? CGround(p.x, p.z) : under) - 0.02f;
                    c.position = p;
                }
                if (!free) gone.Add(c.gameObject);
                else if (c.position != start) moved++;
            }
            foreach (GameObject g in gone) Object.DestroyImmediate(g);
            Object.DestroyImmediate(probe.gameObject);
            return (moved, gone.Count);
        }

        /// <summary>Losas sueltas en los bordes de los caminos de entrada y del este: una de cada tres posiciones, a un lado y a otro.</summary>
        static void BuildCorazonPathEdges(Transform parent, System.Random random)
        {
            Transform edges = Group("Losas de los bordes", parent);
            float R(float a, float b) => a + (float)random.NextDouble() * (b - a);
            string[] slabs = { "Losa_A", "Losa_B", "Losa_C" };
            foreach (var (line, half) in new[] { (cEntrada, CCaminoAncho / 2f), (cEsteAlto, CSenderoAncho / 2f), (cEsteBajo, CSenderoAncho / 2f) })
            {
                List<Vector3> s = CSampleArc(line, 0.8f);
                int side = 1;
                for (int i = 1; i < s.Count - 1; i++)
                {
                    if (i % 3 != 0) continue;
                    Vector3 t = CFlat(s[i + 1] - s[i - 1]), n = new Vector3(-t.z, 0f, t.x);
                    side = -side;
                    float widen = line == cEntrada ? Mathf.Lerp(0f, (CCaminoAnchoPlaza - CCaminoAncho) / 2f, Mathf.Clamp01(1f - Mathf.Abs(s[i].z + 20.5f) / 2.5f)) : 0f;
                    Vector3 at = s[i] + n * (side * (half + widen + R(0.1f, 0.3f)));
                    // La escalinata y la escalera llevan sus propios peldaños.
                    if (Vector3.Distance(at, CEscalinata) < 2.2f || Vector3.Distance(at, CEscaleraSendero) < 1.6f) continue;
                    // Ni bajo el pretil ni dentro de lo ya colocado (en la vuelta salían losas metidas en vallas, rocas, postes y el arco).
                    if (new Vector2(at.x, at.z).magnitude < CAnilloFuera + 0.5f) continue;
                    bool taken = false;
                    foreach (var (q, r) in corazonFootprints) taken |= (new Vector2(at.x, at.z) - q).magnitude < r * 0.8f + 0.3f;
                    if (taken) continue;
                    // La cara de arriba de la losa está 3 cm sobre su origen: con el origen 3 cm sobre el suelo que se ve asoma su canto
                    // (a la altura del camino flotaba sobre el bancal del sendero y quedaba enrasada con la hierba, que la tapaba a trozos).
                    at.y = CGround(at.x, at.z) + 0.03f;
                    CKit(slabs[random.Next(slabs.Length)], edges, at, R(0f, 360f));
                    CFootprint(at, 0.4f);
                }
            }
        }

        /// <summary>
        /// Punto del suelo que la pintura dibuja en el píxel (px, py): donde el rayo de su cámara toca lo que se ve (CGround: el
        /// terreno, el bancal del sendero, las lomas del bosque, la orilla y el lecho del arroyo). Se baja por el rayo de 2 en 2 cm
        /// de altura desde +2,5 m y se afina entre los dos últimos pasos. Con CPx a −0,40 una mata pintada en la ladera del arroyo
        /// caía metros más allá, porque allí el suelo está hasta 1,3 m más bajo.
        /// </summary>
        static Vector3 CPixelSuelo(float px, float py)
        {
            for (float h = 2.5f; h > -4f; h -= 0.02f)
            {
                Vector3 p = CPx(px, py, h);
                if (h > CGround(p.x, p.z)) continue;
                float lo = h, hi = h + 0.02f;
                for (int k = 0; k < 8; k++)
                {
                    float m = (lo + hi) / 2f;
                    Vector3 q = CPx(px, py, m);
                    if (m <= CGround(q.x, q.z)) lo = m;
                    else hi = m;
                }
                Vector3 r = CPx(px, py, (lo + hi) / 2f);
                r.y = CGround(r.x, r.z);
                return r;
            }
            return COnGround(px, py, CFuera);
        }

        /// <summary>Dirección en planta (unitaria) de p al punto más cercano de los caminos.</summary>
        static Vector3 CHaciaCamino(Vector3 p)
        {
            Vector3 best = p;
            float bd = float.MaxValue;
            foreach (var line in new[] { cEntrada, cEsteAlto, cEsteBajo })
                foreach (Vector3 q in CSample(line, 0.25f))
                {
                    float d = new Vector2(q.x - p.x, q.z - p.z).sqrMagnitude;
                    if (d < bd) { bd = d; best = q; }
                }
            return CFlat(best - p);
        }

        /// <summary>Medio ancho del camino de entrada a la altura z (se ensancha a 2,4 m en la plaza del gato).</summary>
        static float CMedioAnchoEntrada(float z) => CCaminoAncho / 2f + Mathf.Lerp(0f, (CCaminoAnchoPlaza - CCaminoAncho) / 2f, Mathf.Clamp01(1f - Mathf.Abs(z + 20.5f) / 2.5f));

        /// <summary>
        /// Si p cae sobre un camino (o a menos de <paramref name="margin"/> de su borde), lo lleva en perpendicular al borde más
        /// <paramref name="margin"/>. La pintura pone flores y bloques al pie de las losas; con el camino trazado algo más ancho que
        /// el pintado, alguna cae encima. Devuelve si lo movió.
        /// </summary>
        static bool CApartaDeCaminos(ref Vector3 p, float margin)
        {
            bool moved = false;
            for (int pass = 0; pass < 2; pass++)
                foreach (var line in new[] { cEntrada, cEsteAlto, cEsteBajo })
                {
                    List<Vector3> s = CSample(line, 0.25f);
                    int best = 0;
                    float bd = float.MaxValue;
                    for (int i = 0; i < s.Count; i++)
                    {
                        float dd = (new Vector2(s[i].x - p.x, s[i].z - p.z)).sqrMagnitude;
                        if (dd < bd) { bd = dd; best = i; }
                    }
                    float half = line == cEntrada ? CMedioAnchoEntrada(s[best].z) : CSenderoAncho / 2f;
                    float d = Mathf.Sqrt(bd);
                    if (d >= half + margin) continue;
                    // Fuera del tramo (pasada la punta del camino) no se aparta: allí acaba en la escalinata o en la escalera.
                    if ((best == 0 || best == s.Count - 1) && d > 0.3f) continue;
                    Vector3 t = CFlat(s[Mathf.Min(best + 1, s.Count - 1)] - s[Mathf.Max(best - 1, 0)]), n = new Vector3(-t.z, 0f, t.x);
                    Vector3 off = new Vector3(p.x - s[best].x, 0f, p.z - s[best].z);
                    float side = Vector3.Dot(off, n) >= 0f ? 1f : -1f;
                    Vector3 q = s[best] + n * side * (half + margin);
                    p = new Vector3(q.x, p.y, q.z);
                    moved = true;
                }
            return moved;
        }

        /// <summary>
        /// ¿Se puede poner algo en p? Fuera del anillo y de sus peldaños, fuera del agua y de las escaleras, y no dentro de lo que ya
        /// está colocado (a menos de la mitad de su radio de su centro: junto a una raíz o un poste sí, encima no).
        /// </summary>
        static bool CSueloLibre(Vector3 p, float margin) => CSueloLibre(p, margin, out _);

        static bool CSueloLibre(Vector3 p, float margin, out string why)
        {
            why = null;
            if (new Vector2(p.x, p.z).magnitude < CAnilloFuera + 0.3f + margin) why = "anillo";
            else if (Vector3.Distance(new Vector3(p.x, CFuera, p.z), CEscalinata) < 2.2f || Vector3.Distance(new Vector3(p.x, CFuera, p.z), CEscaleraSendero) < 1.6f) why = "escalera";
            else if (CArroyoCerca(p.x, p.z, out CArroyoMuestra s, out float d, out int lado) && d < CArroyoAncho(s, lado) + 0.1f + margin) why = $"agua (poza {s.Poza})";
            else
                foreach (var (q, r) in corazonFootprints)
                    if ((new Vector2(p.x, p.z) - q).magnitude < r * 0.5f + margin)
                    {
                        why = $"huella de r {r:0.00} en ({q.x:0.0}, {q.y:0.0})";
                        break;
                    }
            return why == null;
        }

        /// <summary>
        /// Como <see cref="CSueloLibre(Vector3, float)"/>, pero si p cae dentro de lo ya colocado lo aparta de su centro hasta su
        /// borde (como mucho 1,2 m y dos veces): la pintura pone matas y flores pegadas a raíces, postes y bloques.
        /// </summary>
        static bool CSueloSitio(ref Vector3 p, float margin, out string why)
        {
            for (int k = 0; k < 3; k++)
            {
                if (CSueloLibre(p, margin, out why)) return true;
                // En el agua (el cauce de Unity va algo al oeste del pintado entre las filas 520 y 824): a su orilla, por su lado.
                if (k < 2 && why.StartsWith("agua") && CArroyoCerca(p.x, p.z, out CArroyoMuestra s, out float d, out int lado))
                {
                    Vector3 n = new Vector3(s.T.z, 0f, -s.T.x) * lado;
                    Vector3 bank = new Vector3(s.P.x, 0f, s.P.z) + n * (CArroyoAncho(s, lado) + 0.2f + margin);
                    if (Vector2.Distance(new Vector2(bank.x, bank.z), new Vector2(p.x, p.z)) > 1.2f) return false;
                    p = new Vector3(bank.x, p.y, bank.z);
                    continue;
                }
                if (k == 2 || !why.StartsWith("huella")) return false;
                var flat = new Vector2(p.x, p.z);
                foreach (var (q, r) in corazonFootprints)
                {
                    float dist = (flat - q).magnitude, need = r * 0.5f + margin + 0.05f;
                    if (dist >= need) continue;
                    if (need - dist > 1.2f) return false;
                    Vector2 dir = dist > 1e-3f ? (flat - q) / dist : Vector2.right;
                    flat = q + dir * need;
                }
                p = new Vector3(flat.x, p.y, flat.y);
            }
            why = "sin sitio";
            return false;
        }

        /// <summary>Lo que ocupa en planta cada pieza del suelo (radio): para apartarla de los caminos y para las huellas.</summary>
        static float CRadioSuelo(string piece) => piece switch
        {
            "Bloques_A" => 0.6f, "Bloques_B" => 0.45f, "Bloques_C" => 0.4f, "Roca_Gris_A" => 0.7f, "Roca_Gris_B" => 0.9f, "Roca_Musgo_A" => 0.6f,
            "Mata_A" => 0.45f, "Mata_B" => 0.65f, "Losa_A" => 0.45f, "Lavanda_A" => 0.3f, "Lavanda_B" => 0.25f, "Hierba_Flores_A" => 0.3f,
            "Hierba_Flores_B" => 0.3f, "Margaritas_A" => 0.38f, "Margaritas_B" => 0.32f, _ => 0.2f,
        };

        /// <summary>
        /// El suelo de fuera como en la pintura (E43, E55, E56, E60): cada pieza de CSueloPintado (matas, margaritas, lavanda, hierba
        /// con flores, bloques, rocas y una losa, contadas por zonas en la pintura) en el sitio donde está pintada, con un giro de
        /// semilla; las que caen en un camino se apartan a su borde. Antes eran 60 manchas al azar repartidas por igual por todo el
        /// claro, que dejaban paños de hierba lisa donde la pintura tiene matas y flores. Después, solo florecillas sueltas (hierba con
        /// flores, 0,35 m) por la hierba del claro, como las motas blancas y amarillas que la pintura tiene por toda la hierba.
        /// </summary>
        static void BuildCorazonPlants(Transform parent, System.Random random)
        {
            Transform plants = Group("Matas y flores", parent);
            float R(float a, float b) => a + (float)random.NextDouble() * (b - a);
            int placed = 0, moved = 0, skipped = 0;
            var notPlaced = new List<string>();
            foreach (var (px, py, piece) in CSueloPintado)
            {
                float radius = CRadioSuelo(piece);
                bool solid = piece.StartsWith("Bloques") || piece.StartsWith("Roca");
                Vector3 at = CPixelSuelo(px, py);
                if (CApartaDeCaminos(ref at, solid ? radius + 0.15f : radius * 0.5f)) moved++;
                if (!CSueloSitio(ref at, solid ? 0.1f : 0f, out string why))
                {
                    skipped++;
                    notPlaced.Add($"{piece} ({px:0}, {py:0}) en ({at.x:0.0}, {at.z:0.0}): {why}");
                    continue;
                }
                // Lo que se apartó de una huella no puede acabar en un camino.
                Vector3 check = at;
                if (CApartaDeCaminos(ref check, solid ? radius + 0.15f : radius * 0.4f))
                {
                    skipped++;
                    notPlaced.Add($"{piece} ({px:0}, {py:0}): camino tras apartarla");
                    continue;
                }
                // Los bloques y las rocas traen la base algo enterrada; las plantas, a ras; la losa, con su canto a la vista.
                at.y = CGround(at.x, at.z) + (piece.StartsWith("Losa") ? 0.03f : solid ? -0.03f : -0.02f);
                GameObject go = CKit(piece, plants, at, R(0f, 360f));
                go.name = $"{piece} (pintada en {px:0}, {py:0})";
                CFootprint(at, radius);
                placed++;
                // Un corro grande de margaritas pintado son dos corros del kit (los del kit miden 0,5–0,6 m desde la ronda 2 del kit
                // «vegetación», con flores de 20–27 cm; los pintados, de 0,5 a 0,8).
                if (piece == "Margaritas_A")
                {
                    float a = R(0f, Mathf.PI * 2f);
                    Vector3 twin = at + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * 0.45f, probe = twin;
                    if (CSueloLibre(twin, 0f) && !CApartaDeCaminos(ref probe, 0.1f))
                    {
                        twin.y = CGround(twin.x, twin.z) - 0.02f;
                        CKit("Margaritas_B", plants, twin, R(0f, 360f)).name = $"Margaritas_B (pintada en {px:0}, {py:0}, segundo corro)";
                        CFootprint(twin, 0.32f);
                        placed++;
                    }
                }
            }

            // Florecillas sueltas por la hierba del claro, a 0,9 m o más de cualquier otra cosa.
            int sprinkled = 0;
            for (int tries = 0; tries < 3000 && sprinkled < 50; tries++)
            {
                var at = new Vector3(R(-12f, 13f), 0f, R(-26.5f, 9f));
                if (CLimitDistance(at.x, at.z) > -0.3f || !CSueloLibre(at, 0f)) continue;
                Vector3 probe = at;
                if (CApartaDeCaminos(ref probe, 0.3f)) continue;
                bool near = false;
                foreach (var (q, r) in corazonFootprints) near |= (new Vector2(at.x, at.z) - q).magnitude < r + 0.9f;
                if (near) continue;
                at.y = CGround(at.x, at.z) - 0.02f;
                CKit(random.Next(2) == 0 ? "Hierba_Flores_A" : "Hierba_Flores_B", plants, at, R(0f, 360f)).name += " (suelta)";
                CFootprint(at, 0.3f);
                sprinkled++;
            }
            Debug.Log($"[El Bosque] Corazón Blanco, suelo pintado: {placed} piezas por su píxel ({moved} apartadas de un camino), {sprinkled} florecillas sueltas" +
                      (notPlaced.Count > 0 ? $"; sin sitio ({skipped}): {string.Join(", ", notPlaced)}" : ""));
        }
    }
}
