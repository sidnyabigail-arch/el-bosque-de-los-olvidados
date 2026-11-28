using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Luces y efectos del Corazón Blanco (§1, §6 y §10 del plano): el árbol es la lámpara de la escena (su resplandor sobre
    /// la arena y sus propias luces) y los faroles y los cristales de los soportes ponen charcos ámbar; lejos del árbol queda
    /// el cielo frío del anochecer. Efectos: hilos dorados de la campana de Nara al pretil, estelas moradas en el bosque,
    /// motas doradas, pétalos que caen de la copa y halos. La espuma de las cascadas va con el arroyo.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static Color CTreeLight => new Color(1f, 0.84f, 0.6f);
        // Resplandor del árbol sobre la arena (sRGB; en lineal ≈ (1, 0,57, 0,25), el color de CArenaLight de SandboxBuilder.
        // CorazonKit.cs): blanco cálido que vuelve rosado el adoquín gris lila.
        static Color CArenaPoolColor => new Color(1f, 0.78f, 0.54f);

        // TOPE DE LUCES: con OpenGL Core (el Editor de Linux) URP pinta como mucho 32 luces adicionales visibles
        // (UniversalRenderPipeline.maxVisibleAdditionalLights); las que pasan del tope no alumbran nada, y cuáles son depende de
        // lo que vea la cámara: la de juego, que ve menos, alumbraría distinto que la de la pintura. La escena tenía 62 (una por
        // farol). Ahora son 30: los faroles que están juntos (los cuatro de cada zona segura, los pilares vecinos, los dos postes
        // del arco) comparten una luz en su centro, con la suma de sus intensidades; cada farol conserva su halo.
        const int CLightBudget = 30;

        // Luces que hacen del árbol la lámpara de la escena: una en el centro del anillo, bajo la copa, y cuatro bajas en un aro
        // de 6,5 m sobre la mitad sur y los costados (el norte lo alumbran las luces del árbol y los faroles de las zonas; la
        // pintura lo tiene más oscuro, a la sombra de la copa: (125, 103, 102)). Dan un charco cálido casi parejo hasta el
        // pretil, que se apaga a 11–13 m del centro: más allá, la hierba y el bosque quedan con el cielo frío del anochecer, como
        // en la pintura (65, 86, 80 frente a 126, 115, 83 junto al pretil). Bajas (4,5 m) y de alcance corto para no encender
        // las copas de la primera fila del bosque, que empiezan a 12 m.
        static readonly (string name, Vector3 at, float intensity, float range)[] CArenaPool =
        {
            ("Resplandor del árbol: centro", new Vector3(0f, 6.5f, -1f), 22f, 13f),
            ("Resplandor del árbol: 90°", new Vector3(6.5f, 4.5f, 0f), 10f, 10.5f),
            ("Resplandor del árbol: 150°", new Vector3(3.25f, 4.5f, -5.63f), 10f, 10.5f),
            ("Resplandor del árbol: 210°", new Vector3(-3.25f, 4.5f, -5.63f), 10f, 10.5f),
            ("Resplandor del árbol: 270°", new Vector3(-6.5f, 4.5f, 0f), 10f, 10.5f),
        };

        // Los caminos pintados están alumbrados hasta el borde de la pintura (el de la entrada, (158, 131, 132) a 22 m del
        // centro; el sendero del este, gris lila claro): un charco cálido sobre el arco y la plaza del gato, otro en el claro del
        // oeste y uno largo sobre el sendero y el claro del este. Bajos, para que no enciendan el bosque.
        static readonly (string name, Vector3 at, float intensity, float range)[] CPathGlow =
        {
            ("Charco del arco y la plaza", new Vector3(0f, 3.2f, -20.5f), 7f, 10f),
            ("Charco del claro (suroeste)", new Vector3(-6f, 3f, -14f), 4f, 7.5f),
            // Vuelta a pie (2026-11-25): en (11,5, −13) con 10,5 m de alcance quemaba en naranja el tronco del Arbol_Bosque_A de la
            // primera fila en (15,6, −13,6), a 3,7 m (le daba cuatro veces más que ninguna otra luz a ningún árbol). Ahora va sobre el
            // eje del sendero y con menos alcance: al sendero le llega lo mismo (está debajo) y a ese tronco, algo más de un tercio.
            ("Charco del sendero y el claro del este", new Vector3(9.8f, 2.8f, -13.5f), 6f, 8f),
        };
        static Color CLanternLight => new Color(1f, 0.66f, 0.36f);
        static Color CLanternHalo => new Color(0.8f, 0.52f, 0.22f);
        static Color CCrystalLight => new Color(1f, 0.82f, 0.54f);

        // Volúmenes de Corazon_Arbol_Luz ([encaje] del kit «árbol», v4 ronda 3, 2026-11-25), en las coordenadas del pie del
        // tronco: sitio y radio. Por el tope de luces, se encienden en tres grupos (la cruz y su espalda, el brazo oeste y el
        // este, cada uno con su punta y su espalda): una luz por grupo en el centro de sus volúmenes, con la intensidad y el
        // alcance que crecen con la suma de los radios.
        static readonly (string name, Vector3 local, float radius, int group)[] CTreeLights =
        {
            ("cruz", new Vector3(0.45f, 5.00f, 0.70f), 1.00f, 0),
            ("brazo oeste", new Vector3(-1.70f, 5.90f, 0.50f), 0.80f, 1),
            ("brazo este", new Vector3(2.40f, 4.75f, 0.50f), 0.85f, 2),
            ("punta oeste", new Vector3(-4.00f, 4.25f, 0.20f), 0.70f, 1),
            ("punta este", new Vector3(5.00f, 4.45f, 0.30f), 0.70f, 2),
            ("atrás", new Vector3(0.20f, 5.60f, 2.60f), 0.95f, 0),
            ("atrás oeste", new Vector3(-3.00f, 5.60f, 2.30f), 0.75f, 1),
            ("atrás este", new Vector3(3.20f, 5.70f, 2.20f), 0.75f, 2),
        };
        static readonly string[] CTreeLightGroups = { "Luz del árbol: cruz", "Luz del árbol: oeste", "Luz del árbol: este" };

        // Centro del vidrio de cada farol en las coordenadas de la pieza ([encaje] del kit «anillo»; el origen del colgante es su
        // anilla de arriba), e intensidad, alcance y halo de su luz.
        static readonly Dictionary<string, (Vector3 glass, float intensity, float range, float halo)> CLanternGlass = new Dictionary<string, (Vector3, float, float, float)>
        {
            // Charcos ámbar de la pintura (219, 170, 106) de 2–3 m alrededor de cada farol.
            ["Farol"] = (new Vector3(0f, 0.191f, 0f), 1.1f, 3.8f, 0.8f),
            ["Farol_Grande"] = (new Vector3(0f, 0.233f, 0f), 1.25f, 5f, 1.3f),
            ["Farol_Colgante"] = (new Vector3(0f, -0.365f, 0f), 2.8f, 5.5f, 1.0f),   // también alumbra el interior del campanario
        };

        static void BuildCorazonLights(Transform world)
        {
            Transform lights = Group("Luces", world);
            Transform pool = Group("Resplandor sobre la arena", lights);
            foreach (var (name, at, intensity, range) in CArenaPool)
                JardinLight(pool, name, at, CArenaPoolColor, intensity, range);
            foreach (var (name, at, intensity, range) in CPathGlow)
                JardinLight(pool, name, at + Vector3.up * CGround(at.x, at.z), CArenaPoolColor, intensity, range);

            Transform tree = Group("Árbol", lights);
            for (int g = 0; g < CTreeLightGroups.Length; g++)
            {
                Vector3 sum = Vector3.zero;
                float radii = 0f, spread = 0f;
                foreach (var (_, local, radius, group) in CTreeLights)
                    if (group == g) { sum += local * radius; radii += radius; }
                Vector3 center = sum / radii;
                foreach (var (_, local, radius, group) in CTreeLights)
                    if (group == g) spread = Mathf.Max(spread, Vector3.Distance(local, center));
                // Rebajadas en la ronda de contraste: alumbraban por debajo los pisos bajos de la copa y no quedaba sombra entre ellos.
                // La de la cruz (pulido de color, 2026-11-25): más fuerte y dorada, porque lo más luminoso de la pintura es la cruz del
                // tronco y lo de debajo de la copa, en dorado (247, 200, 147) y crema (253, 248, 218); el tronco salía un 20 % oscuro.
                // Árbol v4, ronda 5: 4 (antes 2). Es la que da el crema a los pisos de alrededor de la cruz (248, 216, 194); con 2 el
                // centro de la copa salía blanco rosado. Queda dentro del tronco y no toca la cara que mira a la cámara.
                if (g == 0)
                    JardinLight(tree, CTreeLightGroups[g], CArbolPie + center, new Color(1f, 0.8f, 0.55f), 4f, 4.5f + 3f * radii + spread);
                else
                    JardinLight(tree, CTreeLightGroups[g], CArbolPie + center, CTreeLight, 0.5f + 0.7f * radii, 4.5f + 3f * radii + spread);
            }
            // La cara de arriba de la copa, blanca rosada en la pintura (243, 214, 210) con luces (254, 250, 234): una luz alta y de
            // alcance corto sobre el centro, que alumbra de lleno los pisos de arriba, menos los del medio y nada los bordes (que
            // quedan lila: CorazonEmissionColors), y deja oscuro lo que hay entre las almohadillas. El tronco lo alumbra la luz de la
            // cruz. Pulido: sin tonemapper, con 30 el centro se quemaba (p50 240 frente a 204): 20 y algo más cálida.
            // Árbol v4, ronda 5: lila frío (antes (1, 0,88, 0,8)). La cima pintada es blanca lila (233, 199, 211) y salía melocotón; el
            // calor de la copa lo ponen la luz de la cruz y la flor cálida, que están más abajo.
            JardinLight(tree, "Luz del árbol: sobre la copa", CArbolPie + new Vector3(0.3f, 15f, 0.3f), new Color(0.9f, 0.84f, 1f), 20f, 13f);

            // Faroles: un halo por farol; una luz por grupo de faroles juntos (a menos de 1,8 m; fuera del anillo, a menos de
            // 3,5 m, que junta los dos postes del arco).
            Transform lanterns = Group("Faroles", lights);
            var glasses = new List<(Vector3 at, float intensity, float range)>();
            int n = 0;
            foreach (var (lantern, kind) in corazonLanterns)
            {
                if (!CLanternGlass.TryGetValue(kind, out var spec)) continue;
                Vector3 glass = lantern.TransformPoint(spec.glass);
                BuildHalo(lanterns, $"{kind} {++n} (halo)", glass, spec.halo, CLanternHalo);
                glasses.Add((glass, spec.intensity, spec.range));
            }
            var clusters = new List<List<int>>();
            for (int i = 0; i < glasses.Count; i++)
            {
                Vector3 p = glasses[i].at;
                float join = new Vector2(p.x, p.z).magnitude > 11f ? 3.5f : 1.8f;
                List<int> found = clusters.Find(c => c.Exists(k => Vector3.Distance(glasses[k].at, p) < join));
                if (found != null) found.Add(i);
                else clusters.Add(new List<int> { i });
            }
            n = 0;
            foreach (List<int> cluster in clusters)
            {
                Vector3 center = Vector3.zero;
                float intensity = 0f, range = 0f, spread = 0f;
                foreach (int k in cluster) { center += glasses[k].at; intensity += glasses[k].intensity; range = Mathf.Max(range, glasses[k].range); }
                center /= cluster.Count;
                foreach (int k in cluster) spread = Mathf.Max(spread, Vector3.Distance(glasses[k].at, center));
                // Varios faroles juntos dan un charco mayor, no uno el doble de claro: la suma, rebajada un poco.
                float total = cluster.Count == 1 ? intensity : intensity * 0.75f;
                JardinLight(lanterns, cluster.Count == 1 ? $"Farol {++n}" : $"Faroles {++n} ({cluster.Count} juntos)", center, CLanternLight, total, range + spread);
            }

            // Los cristales de los soportes: ámbar muy claro. (El glifo del sello brilla por su material; lo alumbra el
            // resplandor del centro. El interior del campanario lo alumbra su farol colgante.)
            Transform crystals = Group("Cristales de los soportes", lights);
            n = 0;
            foreach (Transform crystal in corazonCrystals)
            {
                Vector3 at = crystal.TransformPoint(new Vector3(0f, 0.55f, -0.1f));
                JardinLight(crystals, $"Cristal {++n}", at, CCrystalLight, 1.2f, 3.8f);
                BuildHalo(crystals, $"Cristal {n} (halo)", at, 1.4f, new Color(0.85f, 0.66f, 0.36f));
            }

            int count = lights.GetComponentsInChildren<Light>().Length;
            if (count > CLightBudget)
                Debug.LogWarning($"[El Bosque] Corazón Blanco: {count} luces puntuales, más que las {CLightBudget} del tope (URP con OpenGL pinta 32): las que sobren no alumbrarán.");
            else
                Debug.Log($"[El Bosque] Corazón Blanco: {count} luces puntuales ({clusters.Count} de faroles), dentro del tope de {CLightBudget}.");

            BuildCorazonEffects(world);
        }

        // ---------- Efectos del §6 del plano (no son piezas) ----------

        // Hilos dorados (E36): del pedestal de la campana grande de Nara al pretil, entre P07 y P06 («sostiene las conexiones
        // comunitarias», C12.04). Medidos en la pintura (2026-11-25, vuelta a pie): salen juntos de la cara derecha del pedestal
        // (píxel 403, 680; la anilla del pedestal cae en 394, 676), cuelgan como cables y acaban en el pretil en (520, 628), que es
        // la anilla del pilar P07, (572, 635) y (625, 633): rumbos 218 (P07), 207,5 y 201,5. Antes iban de la boca de la campana a
        // P06 (rumbo 196, junto a la escalinata) en recta: uno atravesaba la concha del campanario, otro cruzaba la escalinata a la
        // altura del pecho y acababa dentro del farol de P06, y con 0,34 m de ancho y emisión de 3 a 4 se quemaban en barras blancas.
        // Ahora cada hilo sale hacia el este (rumbo 88°, por delante del arco de la concha y por encima del murete) y se curva en
        // planta hasta llegar al pretil desde fuera; no baja de la cuerda más que su panza. null = el hilo acaba en la anilla de P07.
        // Rumbo de salida y tensores de la curva ajustados a los tres trazos pintados: 7,4 px de error medio desde la cámara de la
        // pintura (12,5 con la salida a 72° y la curva corta) y 0,6 m de holgura a la concha.
        static readonly (float rumbo, string pilar, float sag)[] CHilos = { (218f, "P07", 0.14f), (207.5f, null, 0.11f), (201.5f, null, 0.08f) };
        // Rumbo con el que sale cada hilo del pedestal: más al norte rozaría la concha (a 1 m de alto la concha llega a x 2,48 de su
        // centro en el arco; el pedestal está en x 1,40, z −1,16 del campanario).
        const float CHiloSalida = 88f;
        // Ancho de la cinta: el perfil va en metros en el sombreador (núcleo de 2,4 cm, halo que cae en 3 cm; de lejos, al menos 1,6 y
        // 5 px): desde la cámara de juego (1 px ≈ 1 cm) se lee como una línea de luz y a pie, a medio metro, no es una barra. Sin
        // tonemapper, _Color va tal cual (HDR, sin pasar a lineal): núcleo + halo ≈ (0,8, 0,6, 0,2) sobre el fondo, el dorado claro
        // pintado (250, 225, 140) en el eje del hilo.
        const float CHiloAncho = 0.16f;

        /// <summary>
        /// Puntos de un hilo dorado: Bézier en planta desde <paramref name="from"/> (sale hacia <paramref name="outDir"/>) hasta
        /// <paramref name="to"/> (llega desde fuera, contra <paramref name="inNormal"/>), con la altura de la cuerda y una panza.
        /// </summary>
        static Vector3[] CHiloPuntos(Vector3 from, Vector3 outDir, Vector3 to, Vector3 inNormal, float sag, int count = 40)
        {
            Vector3 a = new Vector3(from.x, 0f, from.z), d = new Vector3(to.x, 0f, to.z);
            float length = Vector3.Distance(a, d);
            Vector3 b = a + outDir * (length * 0.7f), c = d + inNormal * (length * 0.3f);
            var points = new Vector3[count];
            for (int i = 0; i < count; i++)
            {
                float t = i / (count - 1f), u = 1f - t;
                Vector3 p = u * u * u * a + 3f * u * u * t * b + 3f * u * t * t * c + t * t * t * d;
                // Cable que cuelga: la panza, algo hacia el pedestal (el extremo del pretil está más bajo).
                p.y = Mathf.Lerp(from.y, to.y, t) - sag * Mathf.Sin(Mathf.PI * Mathf.Pow(t, 0.85f));
                points[i] = p;
            }
            return points;
        }
        // Estelas moradas (E59, §4.9): cintas que serpentean entre los troncos a 2–4 m: centro (x, z), altura sobre el suelo,
        // largo y rumbo (grados desde +x) de cada una.
        static readonly (float x, float z, float alto, float largo, float rumbo)[] CEstelas =
        {
            (-11f, 12f, 3.2f, 4.2f, 15f), (-14f, 2f, 2.6f, 3.6f, -20f), (-8f, 8f, 3.6f, 3.4f, 5f),
            (12f, 5f, 2.8f, 4.0f, -10f), (14f, -2f, 2.4f, 3.4f, 25f), (18f, 14f, 3.4f, 4.4f, 0f),
        };

        /// <summary>Material de los hilos de luz (sombreador ElBosque/Corazon/Hilo, en Shaders/HiloCorazon.shader).</summary>
        static Material CThreadMaterial(string name, Color color, float core, float coreBoost, float power, float halo,
                                         float spacing, float beadSize, float speed, float beadBoost, float shimmer = 0.25f,
                                         float metricHalfWidth = 0f) =>
            CorazonSpecialMaterial(name, "ElBosque/Corazon/Hilo", m =>
            {
                m.SetFloat("_Shimmer", shimmer);
                // Perfil en metros (núcleo de 1,2 cm de radio y halo de 3 cm, con un mínimo de 0,8 y 3 px): de cerca no engorda.
                m.SetFloat("_Metric", metricHalfWidth > 0f ? 1f : 0f);
                if (metricHalfWidth > 0f)
                {
                    m.SetFloat("_HalfWidth", metricHalfWidth);
                    m.SetFloat("_CoreRadius", 0.012f);
                    m.SetFloat("_HaloRadius", 0.03f);
                    m.SetFloat("_MinCorePx", 0.8f);
                    m.SetFloat("_MinHaloPx", 3f);
                }
                m.SetColor("_Color", color);
                m.SetFloat("_Core", core);
                m.SetFloat("_CoreBoost", coreBoost);
                m.SetFloat("_Power", power);
                m.SetFloat("_HaloAmount", halo);
                m.SetFloat("_BeadSpacing", spacing);
                m.SetFloat("_BeadSize", beadSize);
                m.SetFloat("_BeadSpeed", speed);
                m.SetFloat("_BeadBoost", beadBoost);
                m.renderQueue = (int)RenderQueue.Transparent + 10;
            });

        /// <summary>
        /// Un hilo de luz: LineRenderer orientado a quien mira (no es una lámina vuelta a la cámara de la pintura), en modo
        /// Tile para que el sombreador lea los metros a lo largo del hilo, con las puntas apagadas.
        /// </summary>
        static LineRenderer CThread(Transform parent, string name, Vector3[] points, float width, Material material, float fade = 0.08f)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var line = go.AddComponent<LineRenderer>();
            line.useWorldSpace = false;
            line.positionCount = points.Length;
            line.SetPositions(points);
            line.widthMultiplier = width;
            line.alignment = LineAlignment.View;
            line.textureMode = LineTextureMode.Tile;
            // En modo Tile la u avanza una vez por ancho de la línea: con la escala igual al ancho, la u va en metros.
            line.textureScale = new Vector2(width, 1f);
            line.numCapVertices = 2;
            line.numCornerVertices = 2;
            line.shadowCastingMode = ShadowCastingMode.Off;
            line.receiveShadows = false;
            line.lightProbeUsage = LightProbeUsage.Off;
            line.reflectionProbeUsage = ReflectionProbeUsage.Off;
            line.sharedMaterial = material;
            var gradient = new Gradient();
            gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, fade), new GradientAlphaKey(1f, 1f - fade), new GradientAlphaKey(0f, 1f) });
            line.colorGradient = gradient;
            return line;
        }

        static void BuildCorazonEffects(Transform world)
        {
            Transform effects = Group("Efectos", world);

            // ---- Hilos dorados del pedestal de la campana al pretil: núcleo fino dorado claro con chispas que corren hacia el pretil.
            if (corazonPlaces.TryGetValue("Campanario", out Transform bell))
            {
                Transform threads = Group("Hilos dorados", effects);
                Material gold = CThreadMaterial("Corazon hilo dorado", new Color(0.64f, 0.5f, 0.16f), 0.3f, 1.0f, 2.2f, 0.4f,
                    0.6f, 0.08f, 0.5f, 0.45f, 0.15f, CHiloAncho / 2f);
                // La anilla de los hilos del pedestal ([encaje] del kit «refugios»: (0,37, 0,995, 0) en su cara +x).
                Vector3 from = bell.TransformPoint(CPedestalLocal + Quaternion.Euler(0f, CPedestalGiro, 0f) * CPedestalAnilla);
                Vector3 outDir = bell.TransformDirection(new Vector3(Mathf.Sin(CHiloSalida * Mathf.Deg2Rad), 0f, Mathf.Cos(CHiloSalida * Mathf.Deg2Rad)));
                int k = 0;
                foreach (var (rumbo, pilar, sag) in CHilos)
                {
                    Vector3 outward = CPolar(rumbo, 1f);
                    // En el pilar, su anilla de la cara de fuera; en el muro, en el borde de fuera de la albardilla.
                    Vector3 to = pilar != null
                        ? CPolar(rumbo, CAnilloEje) + Quaternion.Euler(0f, rumbo - 180f, 0f) * CPilarAnilla + outward * 0.015f
                        : CPolar(rumbo, CAnilloFuera) + Vector3.up * (CPretil + 0.015f);
                    Vector3[] points = CHiloPuntos(from, outDir, to, outward, sag);
                    CThread(threads, $"Hilo dorado {++k} (al rumbo {rumbo:0.#})", points, CHiloAncho, gold, 0.03f);
                    // Halo pequeño donde el hilo se ata al pretil.
                    BuildHalo(threads, $"Hilo dorado {k}: nudo", to, 0.28f, new Color(0.5f, 0.33f, 0.11f));
                }
                BuildHalo(threads, "Pedestal de la campana: resplandor de la anilla", from, 0.45f, new Color(0.5f, 0.33f, 0.11f));
            }

            // ---- Estelas moradas entre los troncos: cinta ancha y blanda con cuentas de luz que avanzan despacio.
            Transform trails = Group("Estelas moradas", effects);
            Material violet = CThreadMaterial("Corazon estela morada", new Color(0.38f, 0.17f, 0.72f), 0.2f, 0.8f, 1.4f, 0.7f,
                0.36f, 0.1f, 0.22f, 2.4f);
            var random = new System.Random(4207);
            int e = 0;
            foreach (var (x, z, alto, largo, rumbo) in CEstelas)
            {
                float a = rumbo * Mathf.Deg2Rad;
                Vector3 along = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)), side = new Vector3(-along.z, 0f, along.x);
                Vector3 center = new Vector3(x, CGround(x, z) + alto, z);
                // Pulido (2026-11-25): las pintadas son cintas sueltas e irregulares (dos o tres ondas anchas de alto distinto, que
                // suben o bajan a lo largo), no un zigzag regular: dos ondas de frecuencia y fase al azar, con la amplitud que crece y
                // mengua, una pendiente propia y un ancho que cambia a lo largo.
                float Rnd(float a, float b) => a + (float)random.NextDouble() * (b - a);
                float phase = Rnd(0f, 6.28f), phase2 = Rnd(0f, 6.28f), phase3 = Rnd(0f, 6.28f), phase4 = Rnd(0f, 6.28f);
                float waves = Rnd(1.3f, 2.4f), waves2 = Rnd(3.2f, 4.6f), swell = Rnd(0.6f, 1.1f);
                float amp = Rnd(0.22f, 0.36f), amp2 = Rnd(0.04f, 0.09f), slope = Rnd(-0.5f, 0.5f), drift = Rnd(0.25f, 0.45f), driftWaves = Rnd(0.5f, 0.8f);
                int count = Mathf.CeilToInt(largo / 0.05f) + 1;
                var points = new Vector3[count];
                for (int i = 0; i < count; i++)
                {
                    float u = i / (count - 1f), s = (u - 0.5f) * largo;
                    float envelope = 0.55f + 0.45f * Mathf.Sin(2f * Mathf.PI * swell * u + phase3);
                    float y = amp * envelope * Mathf.Sin(2f * Mathf.PI * waves * u + phase) + amp2 * Mathf.Sin(2f * Mathf.PI * waves2 * u + phase2)
                              + slope * (u - 0.5f);
                    // Serpentea a lo alto (lo que enseña la pintura) y algo de lado, para que tenga volumen al rodearla.
                    points[i] = center + along * s + Vector3.up * y + side * (drift * Mathf.Sin(2f * Mathf.PI * driftWaves * u + phase4));
                }
                LineRenderer trail = CThread(trails, $"Estela morada {++e}", points, 0.3f, violet, 0.14f);
                trail.widthCurve = new AnimationCurve(new Keyframe(0f, Rnd(0.35f, 0.6f)), new Keyframe(Rnd(0.2f, 0.4f), Rnd(0.9f, 1.2f)),
                    new Keyframe(Rnd(0.5f, 0.65f), Rnd(0.55f, 0.8f)), new Keyframe(Rnd(0.75f, 0.85f), Rnd(0.85f, 1.1f)), new Keyframe(1f, Rnd(0.3f, 0.5f)));
            }

            // ---- Motas doradas que suben del árbol (savia) y alguna sobre la arena.
            Transform motes = Group("Motas doradas", effects);
            BuildSparkles(motes, "Motas del tronco", CArbolPie + new Vector3(0f, 2.2f, -1.6f), 4.2f, 3.2f, 70, new Color(1f, 0.78f, 0.38f), 7201);
            BuildSparkles(motes, "Motas bajo la copa", CArbolPie + new Vector3(0f, 6f, -0.5f), 7f, 1.6f, 60, new Color(1f, 0.82f, 0.46f), 7202);
            BuildSparkles(motes, "Motas sobre la arena", new Vector3(0f, 0.9f, -1.5f), 7.5f, 1.2f, 40, new Color(1f, 0.8f, 0.42f), 7203);
            int c = 0;
            foreach (Transform crystal in corazonCrystals)
                BuildSparkles(motes, $"Motas del cristal {++c}", crystal.TransformPoint(new Vector3(0f, 0.6f, -0.2f)), 0.5f, 0.6f, 10,
                    new Color(1f, 0.84f, 0.5f), (uint)(7210 + c));

            // ---- Pétalos que caen de la copa: el sistema de hojas de Valdara con pétalos blancos, rosados y lilas que
            // brillan un poco (salen de la lámpara de la escena) y caen despacio a la arena.
            BuildCorazonPetals(effects);
        }

        static void BuildCorazonPetals(Transform effects)
        {
            const string path = CorazonMaterialFolder + "/Corazon pétalos.mat";
            if (!AssetDatabase.IsValidFolder(CorazonMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Corazon");
            Material petals = LeafMaterial(path, LeafTexture(), transparent: true);
            petals.EnableKeyword("_EMISSION");
            petals.SetColor("_EmissionColor", new Color(0.42f, 0.36f, 0.4f));
            EditorUtility.SetDirty(petals);
            var colors = new Gradient();
            colors.SetKeys(new[]
            {
                new GradientColorKey(new Color(1f, 0.95f, 0.97f), 0f),
                new GradientColorKey(new Color(0.97f, 0.82f, 0.9f), 0.4f),
                new GradientColorKey(new Color(0.84f, 0.74f, 0.96f), 0.75f),
                new GradientColorKey(new Color(1f, 0.9f, 0.74f), 1f),
            }, new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            Transform group = Group("Pétalos", effects);
            Mesh quad = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            // Dos fuentes: la copa entera (despacio) y su borde sur, que es lo que cae sobre la arena delante de la cámara.
            var sources = new[]
            {
                (center: CArbolPie + new Vector3(0f, 8.5f, 0f), radius: 8f, half: 2f, rate: 6f),
                (center: CArbolPie + new Vector3(0f, 7.5f, -4.5f), radius: 5f, half: 1.2f, rate: 4f),
            };
            for (int i = 0; i < sources.Length; i++)
            {
                var s = sources[i];
                float life = Mathf.Max(4f, s.center.y / LeafFallSpeed);
                var source = new LeafSource
                {
                    Parent = group, Center = s.center, Radius = s.radius, HalfHeight = s.half, Rate = s.rate, Life = life,
                    Cap = Mathf.CeilToInt(s.rate * life * 1.25f) + 1,
                };
                LeafEmitter(source, (uint)(7301 + i * 7919), quad, petals, colors, -1);
                ParticleSystem ps = group.GetChild(group.childCount - 1).GetComponent<ParticleSystem>();
                ps.gameObject.name = $"Pétalos que caen {i + 1}";
                var main = ps.main;
                main.startSize = new ParticleSystem.MinMaxCurve(0.09f, 0.15f);
            }
        }
    }
}
