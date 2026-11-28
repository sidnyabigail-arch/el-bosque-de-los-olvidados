using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// El anillo y lo que hay dentro, pieza a pieza (§4.1–§4.6 y §7 del plano), como las barandas de
    /// SandboxBuilder.SumergidaMadera.cs: nada se funde y nada se escala.
    ///   Muro: por cada arco libre, la combinación de Muro_Tramo_A/B/C (2,0 / 1,5 / 1,0 m) cuya suma es el primer múltiplo
    ///   de 0,5 que cubre el hueco; lo que sobra (hasta 0,25 m por punta) entra en el pilar o en el remate. Cada tramo, en el
    ///   punto medio de su cuerda sobre el eje (r 9,775), con el giro «rumbo − 180» (cara de fuera hacia −z local).
    ///   Pilares: en los rumbos de la tabla única <see cref="CPilares"/>, con Farol_Grande y su vidrio encima.
    ///   Sello: tres gradas de ocho cuñas de 45° (con un giro de semilla por grada) y el disco con su glifo.
    ///   Zonas seguras con sus cuatro faroles sobre peana; nichos con su cristal; conductos y juntas a lo largo de sus curvas.
    /// </summary>
    public static partial class SandboxBuilder
    {
        // Faroles colocados (pieza del farol y su luz): SandboxBuilder.CorazonEfectos.cs les pone luz y halo.
        static readonly List<(Transform lantern, string kind)> corazonLanterns = new List<(Transform, string)>();
        static readonly List<Transform> corazonCrystals = new List<Transform>();

        static float CChordAngle(float length) => 2f * Mathf.Asin(Mathf.Clamp(length / (2f * CAnilloEje), -1f, 1f)) * Mathf.Rad2Deg;

        static void BuildCorazonRing(Transform world)
        {
            corazonLanterns.Clear();
            corazonCrystals.Clear();
            Transform ring = Group("Anillo", world);
            Transform wall = Group("Muro", ring);
            Transform pillars = Group("Pilares con farol", ring);
            var random = new System.Random(1931);
            const float pillarHalf = 0.31f, remateLength = 0.70f;

            int arcIndex = 0;
            foreach (var (a, b, ea, eb) in CorazonWallArcs())
            {
                Transform group = Group($"Arco {++arcIndex} ({a:0}°–{b:0}°)", wall);
                // Lo que ocupa cada punta: medio pilar, o un remate (A contra las raíces del árbol, B junto a los nichos). Si el arco
                // no da para las dos cosas (332°–336°), el remate A se desliza bajo las raíces, que lo cubren, y no entra en el pilar.
                float occA = CChordAngle(ea == CEnd.Pilar ? pillarHalf : remateLength), occB = CChordAngle(eb == CEnd.Pilar ? pillarHalf : remateLength);
                float spare = (b - a) - occA - occB, shiftA = 0f, shiftB = 0f;
                if (spare < 0f)
                {
                    if (ea == CEnd.Raices) shiftA = -spare;
                    else if (eb == CEnd.Raices) shiftB = -spare;
                }
                float start = a - shiftA + occA, end = b + shiftB - occB;
                // El remate tiene el lado del tramo en su +x local (encaje del kit «anillo»), que con «rumbo − 180» mira hacia los
                // rumbos menores: al final del arco el muro sigue por ahí; al principio sigue hacia −x y se gira 180° (sus dos
                // caras están trabajadas).
                void Remates()
                {
                    if (ea != CEnd.Pilar)
                    {
                        float c = a - shiftA + CChordAngle(remateLength) / 2f;
                        CKit(ea == CEnd.Raices ? "Muro_Remate_A" : "Muro_Remate_B", group, CPolar(c, CAnilloEje), c);
                    }
                    if (eb != CEnd.Pilar)
                    {
                        float c = b + shiftB - CChordAngle(remateLength) / 2f;
                        CKit(eb == CEnd.Raices ? "Muro_Remate_A" : "Muro_Remate_B", group, CPolar(c, CAnilloEje), c - 180f);
                    }
                }
                float gap = 2f * CAnilloEje * Mathf.Sin((end - start) / 2f * Mathf.Deg2Rad);
                if (end <= start || gap < 0.3f)
                {
                    Remates();
                    continue;
                }
                // Tramos de medio metro: el primer múltiplo de 0,5 que cubre el hueco (y al menos un tramo C).
                int units = Mathf.Max(2, Mathf.CeilToInt(gap / 0.5f - 0.001f));
                // Lo que sobra entra en el pilar o en el remate, hasta 0,25 por punta (encaje del kit «anillo»). Si no basta (el arco
                // de 162° a 170°: 0,35 libres y un tramo C de 1,0), el remate de la punta del nicho se corre hacia el hueco del
                // nicho hasta 0,15 m, que allí no toca nada (el frente del nicho S queda 0,28 m más adentro que el pretil).
                float overlap = (units * 0.5f - gap) / 2f;
                if (overlap > 0.25f && (ea == CEnd.Nicho || eb == CEnd.Nicho))
                {
                    float slide = CChordAngle(Mathf.Min(0.15f, 2f * (overlap - 0.25f)));
                    if (ea == CEnd.Nicho) shiftA += slide;
                    else shiftB += slide;
                    start = a - shiftA + occA;
                    end = b + shiftB - occB;
                    gap = 2f * CAnilloEje * Mathf.Sin((end - start) / 2f * Mathf.Deg2Rad);
                    group.name += $" (remate corrido {Mathf.Min(0.15f, 2f * (overlap - 0.25f)):0.00} m)";
                }
                Remates();
                var pieces = new List<(string piece, float length)>();
                while (units > 0)
                {
                    if (units >= 4 && units - 4 != 1) { pieces.Add(("Muro_Tramo_A", 2.0f)); units -= 4; }
                    else if (units >= 3 && units - 3 != 1) { pieces.Add(("Muro_Tramo_B", 1.5f)); units -= 3; }
                    else { pieces.Add(("Muro_Tramo_C", 1.0f)); units -= 2; }
                }
                // Orden al azar (de semilla) para que el aparejo no se repita de un arco a otro.
                for (int i = pieces.Count - 1; i > 0; i--)
                {
                    int j = random.Next(i + 1);
                    (pieces[i], pieces[j]) = (pieces[j], pieces[i]);
                }
                float total = 0f;
                foreach (var (_, length) in pieces) total += CChordAngle(length);
                float at = (start + end) / 2f - total / 2f;
                foreach (var (piece, length) in pieces)
                {
                    float span = CChordAngle(length), c = at + span / 2f;
                    CKit(piece, group, CPolar(c, CAnilloEje), c - 180f);
                    at += span;
                }
            }

            foreach (var (name, rumbo) in CPilares)
            {
                // Cara de arriba a 0,40 (el pilar pintado apenas asoma de la albardilla) y el farol grande encima.
                Transform pillar = Group($"Pilar {name} ({rumbo:0}°)", pillars);
                pillar.localPosition = CPolar(rumbo, CAnilloEje);
                pillar.localRotation = Quaternion.Euler(0f, rumbo - 180f, 0f);
                CKit("Pilar_Anillo", pillar, Vector3.zero);
                // Los faroles pintados sobre los pilares miden 0,45 × 0,65: son Farol_Grande (§4.1, corregido).
                GameObject lantern = CKit("Farol_Grande", pillar, new Vector3(0f, CPilarAlto, 0f));
                CKit("Farol_Grande_Vidrio", pillar, new Vector3(0f, CPilarAlto, 0f));
                corazonLanterns.Add((lantern.transform, "Farol_Grande"));
            }

            // Postes con farol exentos, dentro del anillo (P02 y P09): Poste_Farol_Bajo con Farol_Grande en su cabeza.
            foreach (var (name, px, py, rumbo) in CPostesExentos)
            {
                Transform post = Group($"Poste exento {name} ({rumbo:0}°)", pillars);
                post.localPosition = CPx(px, py, CArena);
                post.localRotation = Quaternion.Euler(0f, rumbo - 180f, 0f);
                CKit("Poste_Farol_Bajo", post, Vector3.zero);
                GameObject lantern = CKit("Farol_Grande", post, new Vector3(0f, CPosteExentoAlto, 0f));
                CKit("Farol_Grande_Vidrio", post, new Vector3(0f, CPosteExentoAlto, 0f));
                corazonLanterns.Add((lantern.transform, "Farol_Grande"));
            }

            // Escalinata de la entrada, entre P05 y P06: cuatro peldaños de 0,10 que suben de −0,40 a la arena.
            CKit("Escalinata_Entrada", ring, CEscalinata, 0f);
        }

        static void BuildCorazonSeal(Transform world)
        {
            Transform seal = Group("Sello", world);
            var random = new System.Random(77);
            // ---- Gradas: ocho cuñas por grada, giros 0°, 45°… 315° más un giro de semilla de ±10° por grada.
            for (int g = 0; g < 3; g++)
            {
                var (name, piece, cx, cz, r, top) = CSello[g];
                Transform step = Group(name, seal);
                float offset = ((float)random.NextDouble() * 2f - 1f) * 10f;
                // Origen de la cuña en el centro de su grada, a la cota de su cara de abajo (0,20 de tabica vista y 0,20 enterrada).
                Vector3 center = new Vector3(cx, top - 0.4f, cz);
                GameObject front = null;
                float frontAngle = float.MaxValue;
                for (int k = 0; k < 8; k++)
                {
                    float yaw = k * 45f + offset;
                    GameObject wedge = CKit(piece, step, center, yaw);
                    // La cuña de giro 0 mira al sur (rumbo 180): la delantera es la de giro más cercano a 0.
                    float away = Mathf.Abs(Mathf.DeltaAngle(yaw, 0f));
                    if (away < frontAngle) { frontAngle = away; front = wedge; }
                }
                // Rampa invisible en el tramo delantero (decisión 8 del §13): sube la tabica de 0,20 en 0,6 m delante de ella.
                Vector3 riser = new Vector3(cx, top - 0.2f, cz - r);
                CSealRamp(front.transform, riser + Vector3.back * 0.6f, riser + Vector3.forward * 0.12f + Vector3.up * 0.2f);
                // Lo que se pisa: un prisma liso con la cara de arriba en la de la grada (las cuñas no llevan colisión).
                CSealPrism(step, new Vector3(cx, top - 0.4f, cz), r, 0.4f);
                // Por detrás (rumbos 300–60) las huellas se estrechan hasta 0,15 y allí la pintura pone las raíces del árbol: un canto
                // invisible en la espalda de las gradas 2 y 3 para que el gato no baje por donde no puede volver a subir.
                if (g > 0) CSealBackBlock(step, cx, cz, r, top);
            }
            var (_, disc, dx, dz, _, dtop) = CSello[3];
            Transform discGroup = Group("Disco del sello", seal);
            GameObject discPiece = CKit(disc, discGroup, new Vector3(dx, dtop - 0.2f, dz));
            Vector3 discRiser = new Vector3(dx, dtop - 0.2f, dz - CSello[3].r);
            CSealRamp(discPiece.transform, discRiser + Vector3.back * 0.6f, discRiser + Vector3.forward * 0.12f + Vector3.up * 0.2f);
            CSealPrism(discGroup, new Vector3(dx, dtop - 0.2f, dz), CSello[3].r, 0.2f);
            CSealBackBlock(discGroup, dx, dz, CSello[3].r, dtop);
            // El glifo, en (0, 0,16, 0) del disco (encaje del kit «sello»); pieza aparte para encenderlo (C13.05).
            CKit("Sello_Glifo", discGroup, new Vector3(dx, dtop - 0.2f + 0.16f, dz));

            // ---- Raíces que trepan por las gradas (encaje del kit «raíces»): origen al pie de la tabica de su grada, sobre el suelo
            // de abajo, con su +x hacia el centro de la grada (giro = rumbo + 90). A baja dos gradas y pide huellas de 0,48 a 0,60:
            // solo en los costados (rumbos 75–105 y 255–285), al pie de la grada 1 o de la 2. B, una grada con huella de 0,45 o más
            // (rumbos 72–150 y 210–288; las rampas van de 150 a 210). En el costado este el conducto S baja pegado a la grada 2,
            // sobre la huella de la 1, de los rumbos 60 a 140: ahí solo hay raíces en la grada 3, y una en la 1 pasado el conducto.
            // Ronda 2 del kit: A y B llevan dos raíces cada una, y C (tres raíces que bajan de la huella de la grada 3 a la arena, con
            // tabicas en 0, 0,55 y 1,19) cubre el costado oeste, que en la pintura está casi tapado de raíces (det-sello, filas 450–530).
            Transform roots = Group("Raíces de las gradas", seal);
            (string piece, float rumbo, int grada)[] gradeRoots =
            {
                ("Raiz_Grada_C", 262f, 0), ("Raiz_Grada_C", 285f, 0), ("Raiz_Grada_A", 242f, 0), ("Raiz_Grada_A", 300f, 1),
                ("Raiz_Grada_B", 226f, 0), ("Raiz_Grada_B", 214f, 1), ("Raiz_Grada_B", 250f, 2), ("Raiz_Grada_B", 302f, 2),
                ("Raiz_Grada_B", 70f, 2), ("Raiz_Grada_B", 88f, 2), ("Raiz_Grada_B", 105f, 2), ("Raiz_Grada_B", 125f, 2), ("Raiz_Grada_B", 142f, 1),
                ("Raiz_Grada_B", 148f, 0),
            };
            foreach (var (piece, rumbo, g) in gradeRoots)
            {
                var (_, _, cx, cz, r, top) = CSello[g];
                GameObject root = CKit(piece, roots, CPolar(rumbo, r, top - 0.2f, cx, cz), rumbo + 90f);
                root.name = $"{piece} (grada {g + 1}, {rumbo:0}°)";
            }

            BuildCorazonSafeZones(world);
            BuildCorazonNiches(world);
            BuildCorazonConduits(world);
            BuildCorazonJoints(world);
        }

        /// <summary>Prisma de colisión invisible de una grada o del disco, hijo de su grupo; su malla se guarda con las demás.</summary>
        static void CSealPrism(Transform group, Vector3 center, float radius, float height)
        {
            PrismCollider(group, "Colisión (lo que se pisa)", center, radius, radius, height, 40);
            Transform prism = group.Find("Colisión (lo que se pisa)");
            if (prism != null) corazonMeshes.Add(prism.GetComponent<MeshCollider>().sharedMesh);
        }

        /// <summary>Bloqueo invisible a lo largo del canto de atrás de una grada (rumbos 300 a 60 desde su centro), hijo de su grupo.</summary>
        static void CSealBackBlock(Transform group, float cx, float cz, float r, float top)
        {
            Transform block = Group("Espalda (bloqueo bajo las raíces del árbol)", group);
            for (float rumbo = 300f; rumbo < 420f; rumbo += 10f)
            {
                Vector3 a = CPolar(rumbo, r + 0.05f, 0f, cx, cz), b = CPolar(rumbo + 10f, r + 0.05f, 0f, cx, cz);
                BoxCollider box = Blocker("Canto", block, new Vector3((a.x + b.x) / 2f, top + 0.35f, (a.z + b.z) / 2f), new Vector3(Vector3.Distance(a, b) + 0.08f, 0.7f, 0.1f));
                box.transform.localRotation = Quaternion.Euler(0f, CYawX(b - a), 0f);
            }
        }

        /// <summary>Rampa invisible sobre una tabica, como hija de la pieza que sube (la colisión va con lo que se ve).</summary>
        static void CSealRamp(Transform piece, Vector3 foot, Vector3 top)
        {
            Vector3 forward = (top - foot).normalized;
            Vector3 right = Vector3.Cross(Vector3.up, forward).normalized;
            Vector3 normal = Vector3.Cross(forward, right);
            var go = new GameObject("Rampa (colisión)");
            go.transform.SetParent(piece, true);
            go.transform.SetPositionAndRotation((foot + top) / 2f - normal * 0.1f, Quaternion.LookRotation(forward, normal));
            go.AddComponent<BoxCollider>().size = new Vector3(1.6f, 0.2f, Vector3.Distance(foot, top));
        }

        static void BuildCorazonSafeZones(Transform world)
        {
            Transform zones = Group("Zonas seguras", world);
            for (int i = 0; i < CZonas.Length; i++)
            {
                Transform zone = Group($"Zona segura {CZonas[i].name}", zones);
                zone.localPosition = CZonaCentro(i);
                CKit("Zona_Segura", zone, Vector3.zero);
                // El glifo, pieza aparte para encenderlo cuando la zona protege.
                CKit("Zona_Segura_Glifo", zone, new Vector3(0f, 0.08f, 0f));
                foreach (var (sx, sz) in new[] { (-1, -1), (1, -1), (-1, 1), (1, 1) })
                {
                    Vector3 foot = new Vector3(sx * CZonaFarol, 0f, sz * CZonaFarol);
                    CKit("Peana_Farol", zone, foot);
                    GameObject lantern = CKit("Farol", zone, foot + Vector3.up * CPeanaAlto);
                    CKit("Farol_Vidrio", zone, foot + Vector3.up * CPeanaAlto);
                    corazonLanterns.Add((lantern.transform, "Farol"));
                }
            }
        }

        static void BuildCorazonNiches(Transform world)
        {
            Transform niches = Group("Nichos de los soportes", world);
            for (int i = 0; i < CNichos.Length; i++)
            {
                var n = CNichos[i];
                Vector3 origin = CNichoOrigen(i);
                GameObject niche = CKit(n.piece, niches, new Vector3(origin.x, n.h, origin.z), n.giro);
                niche.name = $"{n.piece} ({n.name})";
                if (!n.through)
                {
                    // Raíces del propio nicho entre su dorso y sus costados y el pretil (el muro se corta en el hueco del nicho, que
                    // va girado y no lo toca en toda su trasera): bloqueo en la pieza, hasta que el kit traiga esas raíces.
                    foreach (var (center, size) in new[] { (new Vector3(0f, 0.7f, 1.7f), new Vector3(2.6f, 1.4f, 1.4f)),
                                 (new Vector3(-1.5f, 0.7f, 0.9f), new Vector3(0.8f, 1.4f, 3.0f)), (new Vector3(1.5f, 0.7f, 0.9f), new Vector3(0.8f, 1.4f, 3.0f)) })
                    {
                        var roots = niche.AddComponent<BoxCollider>();
                        roots.center = center;
                        roots.size = size;
                    }
                }
                // El soporte: el cristal entero (como en la pintura) y el roto de C13.01, apagado, en el mismo sitio.
                Vector3 crystal = CNichoCristal(i);
                GameObject whole = CKit("Soporte_Cristal", niche.transform, crystal);
                GameObject broken = CKit("Soporte_Cristal_Roto", niche.transform, crystal);
                broken.SetActive(false);
                corazonCrystals.Add(whole.transform);
            }
        }

        /// <summary>
        /// Conductos (§4.6), encadenados como pide el encaje del kit «raíces»: Conducto_Nacimiento con su origen en el primer
        /// punto de la polilínea (o hasta 1,2 m más hacia el árbol) y su testa 0,70 más allá; tramos de 1,5 m (A recto, B 20° a la
        /// izquierda, C 20° a la derecha), cada uno con su cuerda al rumbo h + g/2, origen en la mitad de la cuerda y saliendo con
        /// rumbo h + g; y Conducto_Boca en la boca del nicho, a ras de la arena, con su +x hacia dentro del muro (giro del nicho
        /// + 180° en A, + 0° en B y + 90° en C) y su testa 0,65 por fuera. Entre todas las cadenas posibles se queda la que acaba
        /// más cerca de la testa de la boca y con su rumbo, sin apartarse de la polilínea pintada. Nada se escala.
        /// </summary>
        static void BuildCorazonConduits(Transform world)
        {
            Transform conduits = Group("Conductos", world);
            var report = new List<string>();
            for (int c = 0; c < CConductos.Length; c++)
            {
                Transform group = Group(CConductos[c].name, conduits);
                List<Vector3> line = CConductoLine(c);
                var n = CNichos[c];
                // Boca: la cara del hueco mira hacia +z del nicho en el pasante (C) y hacia ±x en A y B; su +x va al revés.
                Vector3 face = n.through ? Vector3.forward : new Vector3(Mathf.Sign(n.mouth.x), 0f, 0f);
                Vector3 into = Quaternion.Euler(0f, n.giro, 0f) * -face;
                Vector3 mouth = CNichoPunto(c, new Vector3(n.mouth.x, 0f, n.mouth.z));
                mouth.y = CArena;
                var target = new Vector2(mouth.x - 0.65f * into.x, mouth.z - 0.65f * into.z);
                float hTarget = Mathf.Atan2(into.z, into.x) * Mathf.Rad2Deg;

                Vector2 P0 = new Vector2(line[0].x, line[0].z), d0 = (new Vector2(line[1].x, line[1].z) - P0).normalized;
                float h0Painted = Mathf.Atan2(d0.y, d0.x) * Mathf.Rad2Deg;
                Vector2 Dir(float deg) => new Vector2(Mathf.Cos(deg * Mathf.Deg2Rad), Mathf.Sin(deg * Mathf.Deg2Rad));
                float bestCost = float.MaxValue, bestShift = 0f, bestH0 = 0f;
                int[] best = null;
                foreach (float shift in new[] { 0f, 0.3f, 0.6f, 0.9f, 1.2f })
                    foreach (float dh in new[] { -24f, -16f, -8f, 0f, 8f, 16f, 24f })
                    {
                        Vector2 E0 = P0 - d0 * shift;
                        float h0 = h0Painted + dh;
                        Vector2 start = E0 + Dir(h0) * 0.70f;
                        int guess = Mathf.RoundToInt((target - start).magnitude / 1.5f);
                        for (int count = Mathf.Max(1, guess - 1); count <= Mathf.Min(8, guess + 2); count++)
                        {
                            int combos = 1;
                            for (int k = 0; k < count; k++) combos *= 3;
                            var seq = new int[count];
                            for (int code = 0; code < combos; code++)
                            {
                                int rest = code;
                                Vector2 e = start;
                                float h = h0, deviation = 0f;
                                for (int k = 0; k < count; k++)
                                {
                                    seq[k] = rest % 3;
                                    rest /= 3;
                                    float g = seq[k] == 0 ? 0f : seq[k] == 1 ? 20f : -20f, chord = seq[k] == 0 ? 1.5f : 1.492f;
                                    Vector2 mid = e + Dir(h + g / 2f) * chord / 2f;
                                    deviation += CPolylineDistance(line, mid.x, mid.y, out _, out _);
                                    e += Dir(h + g / 2f) * chord;
                                    h += g;
                                }
                                float cost = 8f * (e - target).magnitude + 0.08f * Mathf.Abs(Mathf.DeltaAngle(h, hTarget)) + deviation / count + 0.3f * shift + 0.01f * Mathf.Abs(dh);
                                if (cost < bestCost)
                                {
                                    bestCost = cost;
                                    best = (int[])seq.Clone();
                                    bestShift = shift;
                                    bestH0 = h0;
                                }
                            }
                        }
                    }

                // Colocar la cadena elegida. El giro de Unity de una pieza que corre por su x al rumbo h es −h.
                Vector2 origin = P0 - d0 * bestShift;
                CKit("Conducto_Nacimiento", group, new Vector3(origin.x, CArenaFloor(origin.x, origin.y), origin.y), -bestH0);
                Vector2 at = origin + Dir(bestH0) * 0.70f;
                float heading = bestH0;
                foreach (int s in best)
                {
                    float g = s == 0 ? 0f : s == 1 ? 20f : -20f, chord = s == 0 ? 1.5f : 1.492f;
                    Vector2 mid = at + Dir(heading + g / 2f) * chord / 2f;
                    string piece = s == 0 ? "Conducto_Tramo_A" : s == 1 ? "Conducto_Tramo_B" : "Conducto_Tramo_C";
                    CKit(piece, group, new Vector3(mid.x, CArenaFloor(mid.x, mid.y), mid.y), -(heading + g / 2f));
                    at += Dir(heading + g / 2f) * chord;
                    heading += g;
                }
                CKit("Conducto_Boca", group, mouth, CYawX(into));
                report.Add($"{CConductos[c].name}: {best.Length} tramos, acaba a {(at - target).magnitude:0.00} m de la boca y {Mathf.Abs(Mathf.DeltaAngle(heading, hTarget)):0}° de su eje");
            }
            Debug.Log("[El Bosque] Corazón Blanco, conductos: " + string.Join("; ", report));
        }

        /// <summary>
        /// Juntas de raíz (§4.2): raíces claras tendidas sobre el adoquín a lo largo de las juntas entre sectores, colocadas como
        /// pide el encaje del kit «raíces»: cada pieza con su cuerda sobre la curva (origen en la mitad de la cuerda, +x hacia
        /// fuera). A (recta, 2,0) donde la curva va derecha; B (1,8, tuerce 25° a la izquierda) donde tuerce, girada 180° si
        /// tuerce a la derecha; C (1,2, arranque en Y, extremo grueso de Ø 0,34 que sale de la tierra) donde la junta nace: al pie
        /// del sello y después de un nicho. La central (J3) es una Y: dos raíces que nacen del frente del sello a ±8° y se juntan a
        /// r ≈ 6. J6 y J7 no llevan piezas: de la grada 1 al pretil pasan a menos de 3,3 m del tronco, donde la junta son las
        /// raíces del propio árbol (J1, J2, F1, F2, W1, W2, E1 y E2 del encaje del kit «árbol»).
        /// </summary>
        static void BuildCorazonJoints(Transform world)
        {
            Transform joints = Group("Juntas de raíz", world);
            for (int j = 0; j < CJuntas.Length; j++)
            {
                if (CJuntas[j].name == "J6" || CJuntas[j].name == "J7") continue;
                Transform group = Group(CJuntas[j].name, joints);
                var curve = new List<Vector3>();
                for (int k = 0; k <= 24; k++) curve.Add(CJuntaPoint(j, Mathf.Lerp(0.03f, 0.97f, k / 24f)));
                bool fromSeal = true;
                if (CJuntas[j].name == "J3")
                {
                    // Dos ramas desde el sello hasta r 6 y, desde allí, una sola raíz hasta la escalinata.
                    float r0 = CSectorDentro(180f) + 0.05f;
                    Vector3 knot = CPolar(180f, 6f);
                    foreach (float side in new[] { -8f, 8f })
                    {
                        Vector3 s0 = CPolar(180f + side, r0);
                        CJointRun(group, new List<Vector3> { s0, Vector3.Lerp(s0, knot, 0.5f) + CPolar(180f + side * 3f, 0.1f), knot }, true);
                    }
                    // Ni dentro del sello ni sobre la escalinata de la entrada.
                    curve.RemoveAll(p => p.magnitude < 6.0f || p.magnitude > 8.9f);
                    curve.Insert(0, CPolar(180f, 5.95f));
                    fromSeal = false;
                }
                CJointRun(group, curve, fromSeal);
            }
        }

        /// <summary>Pone piezas de junta seguidas a lo largo de una curva; empieza con una C si la junta nace ahí.</summary>
        static void CJointRun(Transform parent, List<Vector3> curve, bool startWithC)
        {
            var arc = new List<float> { 0f };
            for (int i = 1; i < curve.Count; i++) arc.Add(arc[i - 1] + Vector3.Distance(curve[i - 1], curve[i]));
            Vector3 At(float s)
            {
                for (int i = 1; i < curve.Count; i++)
                    if (s <= arc[i]) return Vector3.Lerp(curve[i - 1], curve[i], Mathf.InverseLerp(arc[i - 1], arc[i], s));
                return curve[curve.Count - 1];
            }
            float total = arc[arc.Count - 1], at = 0f;
            bool needC = startWithC;
            while (at < total - 0.5f)
            {
                string piece;
                bool flip = false;
                if (needC) piece = "Raiz_Junta_C";
                else
                {
                    // Cuánto tuerce la curva en los 1,8 m siguientes (positivo: a la derecha, vista desde arriba).
                    Vector3 p0 = At(at), p1 = At(at + 0.9f), p2 = At(at + 1.8f);
                    float turn = Vector3.SignedAngle(CFlat(p1 - p0), CFlat(p2 - p1), Vector3.up);
                    piece = Mathf.Abs(turn) < 5f ? "Raiz_Junta_A" : "Raiz_Junta_B";
                    flip = piece == "Raiz_Junta_B" && turn > 0f;
                }
                float length = piece == "Raiz_Junta_A" ? 2.0f : piece == "Raiz_Junta_B" ? 1.8f : 1.2f;
                Vector3 a = At(at), b = At(Mathf.Min(at + length, total)), mid = (a + b) / 2f;
                // Las testas pasan 0,03 de su largo útil: se solapan con la siguiente.
                at += length - 0.03f;
                // Ni bajo el tronco ni sobre un nicho o sus raíces (J1 y J5 pasan bajo los nichos NO y NE): después, la junta
                // vuelve a nacer con una C.
                if (Vector3.Distance(new Vector3(mid.x, 0f, mid.z), CArbolPie) < 3.3f || CNearNiche(mid))
                {
                    needC = true;
                    continue;
                }
                needC = false;
                CKit(piece, parent, new Vector3(mid.x, CArena, mid.z), CYawX(b - a) + (flip ? 180f : 0f));
            }
        }
    }
}
