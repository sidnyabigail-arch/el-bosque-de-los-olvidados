using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Valdara (P07, §9.3–9.5; rediseño v4 de H8): el recorrido S00–S09 sobre el plano de
    /// Art/Valdara/rediseno-v4. La plaza está en el origen; un mismo río baja del noreste, pasa junto a
    /// la rueda del molino, separa la biblioteca de la aldea y rodea la aldea por el oeste y el sur.
    /// Se llega por el sur (puente A, que se repara) y el arco de raíces; la cabaña de Brumo está al
    /// oeste, la casa de Pip al este y el molino al norte, en la otra orilla: se llega por la pasarela
    /// (C, el atajo de la elección) o por el puente de piedra (D) junto al depósito (§9.6). La biblioteca
    /// tiene su propio puente (B). El molino está en SandboxBuilder.Molino.cs, la aldea en
    /// SandboxBuilder.Aldea.cs y el suelo con el río en SandboxBuilder.Terreno.cs. Se puede volver a ejecutar.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string ValdaraPath = Root + "/Scenes/Valdara.unity";
        /// <summary>Versión del plano: una partida guardada con otro plano reaparece en un punto seguro.</summary>
        const string ValdaraLayout = "valdara-v6-combate-mojon";

        static readonly Vector3 ValdaraSpawn = new Vector3(21.6f, 0f, -141.4f);
        /// <summary>
        /// Tramo de entrada entre el arco de raíces y la plaza (era el claro del combate; el combate pasó al claro del
        /// mojón del sendero). Aquí queda el gato al acabar la bienvenida: el decorado grande no lo ocupa.
        /// </summary>
        static readonly Vector3 ClearingCenter = new Vector3(-3.2f, 0f, -17.5f);
        static readonly Vector3 CabinCenter = new Vector3(-29.5f, 0f, 5.5f);
        static readonly Vector3 PipSectorCenter = new Vector3(28.5f, 0f, 3.5f);
        /// <summary>Pasarela del molino (C): el atajo que se puede proteger. Cruza el río de sur a norte.</summary>
        static readonly Vector3 Footbridge = new Vector3(-18f, 0f, 40.8f);
        static readonly Vector3 DepositCenter = new Vector3(26.8f, 0f, 45.4f);
        /// <summary>Umbral del molino: la puerta mira al oeste, hacia el patio; la rueda queda en el muro sur, sobre el río.</summary>
        static readonly Vector3 MillDoor = new Vector3(-12.5f, 0f, 47f);
        const float MillYaw = 90f;
        /// <summary>Rueda del molino, en mill-local: en el muro del río de la casa alta.</summary>
        static readonly Vector3 MillWheelLocal = new Vector3(4.6f, 1.6f, 10.6f);
        static Vector3 WheelCenter => MillDoor + Quaternion.Euler(0f, MillYaw, 0f) * new Vector3(MillWheelLocal.x, 0f, MillWheelLocal.z);

        // Los cuatro cruces del río (§9.5, v4): A llegada, B biblioteca, C pasarela (ver Footbridge), D piedra.
        static readonly Vector3 BridgeA = new Vector3(-5f, 0f, -30.5f);
        static readonly Vector3 BridgeB = new Vector3(-30f, 0f, 29f);
        const float BridgeBYaw = 27.4f;
        /// <summary>El puente de piedra cruza el arroyo al pie de la cascada que baja de la loma.</summary>
        static readonly Vector3 BridgeD = new Vector3(18.2f, 0f, 45.6f);
        static readonly Vector3 EntranceArch = new Vector3(-5f, 0f, -26.6f);

        // Camino de piedras blancas, del punto de partida al puente A.
        // El sendero de llegada, de sur a norte (SandboxBuilder.Sendero.cs lo dibuja y lo cierra).
        static Vector3[] EntranceRoad => System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Reverse(System.Linq.Enumerable.Take(SenderoRoute, SenderoRoute.Length - 2)));
        // De dónde viene el camino: un punto dentro del bosque de fondo, fuera de la zona de juego.
        static readonly Vector3 RoadFromForest = new Vector3(26.5f, 0f, -154f);
        // Suelo dibujado: la zona de juego y el bosque de fondo que la rodea.
        static readonly Rect GroundArea = new Rect(-96f, -184f, 236f, 400f);

        [MenuItem("El Bosque/Construir Valdara")]
        public static void BuildValdara()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "valdara";
            placedTrees.Clear();
            PixelArt.SetupRenderer();

            BuildLighting();
            GameObject cat = BuildCat(ValdaraSpawn, -20f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 220f;
            // Lo que queda más allá del último árbol es penumbra de bosque, no cielo.
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.05f, 0.1f, 0.1f);
            // Luz y posprocesado de los conceptos pintados (SandboxBuilder.Ambiente.cs).
            BuildAtmosphere(camera);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            DialogueRunner runner = BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);
            AnchorChoiceView choiceView = AddP05Interface(cat, director, "Sigue el camino de piedras hacia Valdara.");

            Transform world = new GameObject("Mundo").transform;
            BuildTerrain(world);
            BuildBridges(world);
            BuildForest(world);
            BuildEntrance(world, runner);
            BuildSenderoArena(world, cat, director);
            BuildPlaza(world, runner, cat.transform);
            Transform cabin = BuildCabin(world, runner);
            BuildChoiceSites(world, director, choiceView);
            DressAnchorSites(world.Find("Arraigo"));

            Transform sector = Group("Sector de Pip", world);
            sector.SetLocalPositionAndRotation(PipSectorCenter, Quaternion.identity);
            NightSequence night = BuildNight(world, cabin, sector, cat, director);
            SetString(night, "dawnObjective", "Amanece. Enséñale a Brumo la cinta de Pip.");
            BuildPipWing(sector.Find("Casa de Pip"));
            Light[] lamps = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Concat(
                world.Find("Faroles").GetComponentsInChildren<Light>(), sector.Find("Casa de Pip/Farol de Pip").GetComponentsInChildren<Light>()));
            SetRefs(night.GetComponent<TimeOfDay>(), "lamps", lamps);
            BuildElio(world, sector, runner);

            BuildMill(world, cat, director, runner);
            BuildVillage(world);
            BuildForestBackdrop(world, GroundArea);
            BuildWhiteHeart(world);
            BuildDecor(world);
            // Hojas de otoño que caen de los árboles (SandboxBuilder.Hojas.cs).
            BuildFallingLeaves(world);
            BuildRouteProgress(cat);
            BuildSaveLayout(night.GetComponent<SaveSystem>(), world, cabin, sector);
            BuildReviewCamera(world);
            // Capa de decorado y pase de contorno vacío apagado: TER e INS no dibujan todo el bosque.
            Rendimiento.Apply(world);

            EditorSceneManager.SaveScene(scene, ValdaraPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Valdara construida en {ValdaraPath}");
        }

        /// <summary>Escenas jugables que Unity incluye en el build. Las regiones se regeneran desde sus builders.</summary>
        static void RegisterScenes()
        {
            var scenes = new System.Collections.Generic.List<EditorBuildSettingsScene>();
            // La de inicio va primera: es la que arranca el juego compilado.
            foreach (string path in new[] { InicioPath, ValdaraPath, ScenePath, JardinPath, PantanoPath, SumergidaPath, SubScene })
                if (AssetDatabase.LoadAssetAtPath<SceneAsset>(path) != null) scenes.Add(new EditorBuildSettingsScene(path, true));
            EditorBuildSettings.scenes = scenes.ToArray();
        }

        // ---------- Terreno, límites y caminos ----------

        static void BuildTerrain(Transform world)
        {
            // Suelo con el río hundido y la loma del noreste (SandboxBuilder.Terreno.cs). Las orillas
            // tienen bloqueos altos (también en la loma) con hueco solo en los cuatro puentes.
            BuildGround(world, GroundArea);
            RiverWalls(world.Find("Río"), (BridgeA, 0.78f), (BridgeB, 0.95f), (Footbridge, 0.85f), (BridgeD, 1.3f));

            // Límites: lo que no cierra el río lo cierran el bosque y la loma (BuildForest). Cada tramo
            // empieza y acaba sobre el eje del río, dentro de su bloqueo.
            Transform bounds = Group("Límites (bloqueo)", world);
            WallChain("Límite de la llegada", bounds, new[]
            {
                new Vector3(-28f, 0f, -23.84f), new Vector3(-26f, 0f, -40f), new Vector3(-42f, 0f, -60f), new Vector3(-42f, 0f, -156f), new Vector3(52f, 0f, -156f),
                new Vector3(52f, 0f, -60f), new Vector3(30f, 0f, -45f), new Vector3(27.5f, 0f, -40.25f),
            }, 1f, 3f);
            WallChain("Límite este", bounds, new[]
            {
                new Vector3(40.5f, 0f, -46.5f), new Vector3(42f, 0f, -30f), new Vector3(42f, 0f, 30f), new Vector3(36.5f, 0f, 40.5f),
                new Vector3(32.5f, 0f, 48.8f), new Vector3(27f, 0f, 50.6f), new Vector3(21f, 0f, 53.4f),
            }, 1f, 8f);
            WallChain("Límite norte del molino", bounds, new[]
            {
                new Vector3(26f, 0f, 57.5f), new Vector3(14f, 0f, 59.6f), new Vector3(-26f, 0f, 58.6f), new Vector3(-27f, 0f, 47.5f),
                new Vector3(-24.9f, 0f, 36.7f),
            }, 1f, 8f);
            WallChain("Límite de la biblioteca", bounds, new[]
            {
                new Vector3(-27f, 0f, 47.5f), new Vector3(-31.5f, 0f, 52.5f), new Vector3(-44f, 0f, 51f), new Vector3(-49.5f, 0f, 40f),
                new Vector3(-48.5f, 0f, 28f), new Vector3(-44f, 0f, 15f), new Vector3(-38f, 0f, 12.2f),
            }, 1f, 4f);

            // Caminos: solo dibujados. Cortos y algo curvos; se cortan en las orillas.
            Transform paths = Group("Caminos", world);
            Material dirt = Mat("Camino", new Color(0.55f, 0.46f, 0.33f));
            // El tramo de llegada, al sur del río, lo dibuja el sendero (SandboxBuilder.Sendero.cs).
            // Del puente A al arco y por el claro a la plaza.
            PathChain(paths, dirt, 3f, new Vector3(-5f, 0f, -28.7f), EntranceArch, new Vector3(-4f, 0f, -22f), new Vector3(-2.4f, 0f, -16f),
                new Vector3(-0.8f, 0f, -11.6f), new Vector3(0f, 0f, -9f));
            // Oeste: carpintería y cabaña.
            PathChain(paths, dirt, 2.6f, new Vector3(-9f, 0f, 1.1f), new Vector3(-13.5f, 0f, 2.6f), new Vector3(-17.5f, 0f, 3.2f),
                new Vector3(-22.5f, 0f, 2.6f), new Vector3(-26.5f, 0f, 1.6f), new Vector3(-29.5f, 0f, 2.3f));
            // Noroeste: casa de Nara, pasarela C y puente B.
            PathChain(paths, dirt, 2.4f, new Vector3(-6.3f, 0f, 6.6f), new Vector3(-9.6f, 0f, 12f), new Vector3(-12.6f, 0f, 17.5f),
                new Vector3(-14.6f, 0f, 23f), new Vector3(-16.5f, 0f, 29.5f), new Vector3(-17.7f, 0f, 34.5f), new Vector3(-18f, 0f, 37.5f));
            PathChain(paths, dirt, 2f, new Vector3(-14.6f, 0f, 23f), new Vector3(-18.2f, 0f, 25.1f), new Vector3(-22.6f, 0f, 26.4f),
                new Vector3(-26.4f, 0f, 27.2f));
            // Norte: escalinata de la casa comunal.
            PathChain(paths, dirt, 2.6f, new Vector3(0f, 0f, 9f), new Vector3(0f, 0f, 13.9f));
            // Noreste: taller de Timo, viviendas, depósito y puente D.
            PathChain(paths, dirt, 2.6f, new Vector3(6.3f, 0f, 6.6f), new Vector3(10f, 0f, 11f), new Vector3(13.4f, 0f, 16.8f),
                new Vector3(16.8f, 0f, 22f), new Vector3(21.5f, 0f, 24.6f), new Vector3(24.2f, 0f, 30f), new Vector3(24.8f, 0f, 36f),
                new Vector3(24.6f, 0f, 41f), new Vector3(23.6f, 0f, 44.2f), new Vector3(22.4f, 0f, 45.6f));
            PathChain(paths, dirt, 1.8f, new Vector3(21.5f, 0f, 24.6f), new Vector3(25.5f, 0f, 21.6f), new Vector3(29.2f, 0f, 19.5f));
            PathChain(paths, dirt, 1.8f, new Vector3(24.5f, 0f, 33f), new Vector3(27.5f, 0f, 33.8f), new Vector3(29.7f, 0f, 34f));
            // Este: casa de Pip y Elio, y el sendero que se pierde en el bosque.
            PathChain(paths, dirt, 2.8f, new Vector3(9f, 0f, -0.8f), new Vector3(14f, 0f, -2.2f), new Vector3(18.5f, 0f, -3.2f),
                new Vector3(23f, 0f, -3.4f), new Vector3(27f, 0f, -1.6f), new Vector3(28.5f, 0f, 0.6f));
            Material trail = Mat("Sendero", new Color(0.5f, 0.44f, 0.3f));
            PathChain(paths, trail, 1.6f, new Vector3(31f, 0f, -3.2f), new Vector3(36f, 0f, -5f), new Vector3(39f, 0f, -5.6f), new Vector3(43.5f, 0f, -7f));
            // Ribera del molino: del puente D, por detrás del molino, al patio.
            PathChain(paths, dirt, 2.4f, new Vector3(14f, 0f, 45.6f), new Vector3(11f, 0f, 48.3f), new Vector3(6f, 0f, 52.4f),
                new Vector3(3f, 0f, 53.6f), new Vector3(-4f, 0f, 54.2f), new Vector3(-10f, 0f, 53.8f), new Vector3(-14f, 0f, 52.4f));
            PathChain(paths, trail, 1.5f, new Vector3(3f, 0f, 53.6f), new Vector3(4f, 0f, 55.8f), new Vector3(4.5f, 0f, 57.6f));
            // Biblioteca: del puente B a la puerta del árbol.
            PathChain(paths, trail, 1.8f, new Vector3(-33.2f, 0f, 30.7f), new Vector3(-37f, 0f, 31.4f), new Vector3(-41.5f, 0f, 33.2f), new Vector3(-43.6f, 0f, 36.4f));

            // Faroles para orientarse de noche (§14.3).
            Transform lamps = Group("Faroles", world);
            foreach (Vector3 p in new[]
            {
                new Vector3(5.1f, 0f, -8.9f), new Vector3(-7.3f, 0f, -7.3f), new Vector3(-8.9f, 0f, 5.2f), new Vector3(-3.2f, 0f, 9.8f),
                new Vector3(4.4f, 0f, 9.3f), new Vector3(10f, 0f, 2.6f),
                new Vector3(-20f, 0f, 1f), new Vector3(-11.6f, 0f, 14.6f), new Vector3(-25.6f, 0f, 25.6f), new Vector3(-16.1f, 0f, 36f),
                new Vector3(-14.4f, 0f, 44f), new Vector3(-22.6f, 0f, 50.5f), new Vector3(7.6f, 0f, 49.6f), new Vector3(-3.5f, 0f, 55.7f),
                new Vector3(12.9f, 0f, 13.4f), new Vector3(23.2f, 0f, 33.4f), new Vector3(26.6f, 0f, 41.4f), new Vector3(15.8f, 0f, -0.6f),
                new Vector3(21.3f, 0f, -1.2f), new Vector3(-40.4f, 0f, 35.2f), new Vector3(-45.8f, 0f, 35.6f), new Vector3(-7.4f, 0f, -42f),
            })
                Lamppost(lamps, p);
        }

        /// <summary>
        /// Bloqueos invisibles sobre el cauce del río (todo su ancho, de −1 a 5 m de alto), con hueco donde
        /// cruzan los puentes. Los tramos se juntan entre huecos para no llenar la escena de cajas.
        /// </summary>
        static void RiverWalls(Transform parent, params (Vector3 center, float halfGap)[] gaps)
        {
            Transform walls = Group("Orillas (bloqueo)", parent);
            // Los puentes cruzan perpendiculares al río: el hueco llega justo a sus barandillas invisibles.
            bool Open(Vector3 p)
            {
                foreach (var (center, halfGap) in gaps)
                    if (new Vector2(p.x - center.x, p.z - center.z).magnitude < halfGap) return true;
                return false;
            }
            for (int i = 1; i < River.Length; i++)
            {
                Vector3 a = River[i - 1], b = River[i], d = (b - a).normalized;
                int samples = Mathf.CeilToInt(Vector3.Distance(a, b) / 0.2f);
                int runStart = -1;
                for (int k = 0; k <= samples; k++)
                {
                    bool blocked = k < samples && !Open(Vector3.Lerp(a, b, (k + 0.5f) / samples));
                    if (blocked && runStart < 0) runStart = k;
                    if (blocked || runStart < 0) continue;
                    Vector3 from = Vector3.Lerp(a, b, (float)runStart / samples), to = Vector3.Lerp(a, b, (float)k / samples);
                    // Se alargan en los codos para que no quede rendija entre tramos.
                    if (runStart == 0) from -= d * 0.6f;
                    if (k == samples) to += d * 0.6f;
                    var go = new GameObject("Orilla (bloqueo)");
                    go.transform.SetParent(walls, false);
                    go.transform.localPosition = (from + to) / 2f + Vector3.up * 4f;
                    go.transform.localRotation = Quaternion.LookRotation(d);
                    go.AddComponent<BoxCollider>().size = new Vector3(RiverTop * 2f + 0.3f, 10f, Vector3.Distance(from, to));
                    runStart = -1;
                }
            }
        }

        // ---------- Puentes ----------

        /// <summary>
        /// Los cuatro cruces del río con su tablero pisable (malla o caja) y barandillas invisibles. A, el
        /// de la llegada, se construye con la entrada porque se repara (BuildPlankBridge).
        /// </summary>
        static void BuildBridges(Transform world)
        {
            Transform bridges = Group("Puentes", world);

            // B: puente permanente de la biblioteca, arqueado.
            Transform b = Group("Puente de la biblioteca (B)", bridges);
            b.SetLocalPositionAndRotation(BridgeB, Quaternion.Euler(0f, BridgeBYaw, 0f));
            Kit("Puente_Biblioteca", b, Vector3.zero);
            BridgeDeck(b, 3.3f, 1.5f, 0.42f);
            BridgeRails(b, 3.3f, 0.82f);

            // D: puente de piedra, acceso permanente al molino.
            Transform d = Group("Puente de piedra (D)", bridges);
            d.localPosition = BridgeD;
            Kit("Puente_Piedra", d, Vector3.zero);
            BridgeDeck(d, 3.9f, 2.1f, 0.55f);
            BridgeRails(d, 3.9f, 1.15f);
        }

        /// <summary>Tablero pisable de un puente que cruza a lo largo de x local: sube de 0 a <paramref name="crown"/> en el centro.</summary>
        static void BridgeDeck(Transform bridge, float half, float width, float crown)
        {
            const int n = 16;
            var vertices = new System.Collections.Generic.List<Vector3>();
            var triangles = new System.Collections.Generic.List<int>();
            for (int i = 0; i <= n; i++)
            {
                float x = -half - 0.3f + (2f * half + 0.6f) * i / n;
                float y = Mathf.Abs(x) >= half ? 0f : crown * (1f - (x / half) * (x / half));
                foreach (float z in new[] { -width / 2f, width / 2f }) vertices.Add(new Vector3(x, y + 0.01f, z));
                foreach (float z in new[] { -width / 2f, width / 2f }) vertices.Add(new Vector3(x, y - 0.3f, z));
                if (i == 0) continue;
                int k = i * 4, j = k - 4;
                triangles.AddRange(new[] { j, j + 1, k, k, j + 1, k + 1 });             // arriba
                triangles.AddRange(new[] { j + 2, k + 2, j + 3, j + 3, k + 2, k + 3 }); // abajo
                triangles.AddRange(new[] { j, k, j + 2, j + 2, k, k + 2 });             // lado −z
                triangles.AddRange(new[] { j + 1, j + 3, k + 1, k + 1, j + 3, k + 3 }); // lado +z
            }
            var mesh = new Mesh { name = $"Tablero de {bridge.name}" };
            mesh.SetVertices(vertices);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            var deck = new GameObject("Tablero (colisión)");
            deck.transform.SetParent(bridge, false);
            deck.AddComponent<MeshCollider>().sharedMesh = mesh;
        }

        /// <summary>Barandillas invisibles de un puente, de orilla a orilla (a lo largo de x local, o de z).</summary>
        static void BridgeRails(Transform bridge, float half, float side, bool alongZ = false)
        {
            foreach (float s in new[] { -1f, 1f })
                Blocker("Barandilla (bloqueo)", bridge,
                    alongZ ? new Vector3(s * (side + 0.1f), 0.9f, 0f) : new Vector3(0f, 0.9f, s * (side + 0.1f)),
                    alongZ ? new Vector3(0.2f, 2.2f, 2f * half + 0.6f) : new Vector3(2f * half + 0.6f, 2.2f, 0.2f));
        }

        static void BuildForest(Transform world)
        {
            // Referencias altas y bordes legibles (§9.5); sus copas se ocultan si tapan al gato.
            Transform forest = Group("Bosque", world);
            var random = new System.Random(7);
            // Por fuera de los límites: la llegada, el este, la loma del norte y la biblioteca.
            // La llegada la cierra el bosque del sendero (BuildSenderoForest).
            TreeLine(forest, random, 5.5f, new Vector3(45f, 0f, -48f), new Vector3(45f, 0f, 30f), new Vector3(39.5f, 0f, 42f), new Vector3(36.5f, 0f, 50.5f));
            TreeLine(forest, random, 5.5f, new Vector3(23f, 0f, 62f), new Vector3(-28f, 0f, 61.6f), new Vector3(-30f, 0f, 51f));
            // El bosque de la biblioteca se aparta del claro de lectura: desde el corro se ve el árbol entero.
            TreeLine(forest, random, 5f, new Vector3(-33f, 0f, 55.5f), new Vector3(-45.5f, 0f, 54.5f), new Vector3(-56f, 0f, 43f), new Vector3(-56.5f, 0f, 27f), new Vector3(-47.5f, 0f, 15f));
            // Franja de bosque entre el patio del molino y el claro de la biblioteca.
            TreeLine(forest, random, 4f, new Vector3(-28.5f, 0f, 39.5f), new Vector3(-29.5f, 0f, 47f), new Vector3(-29f, 0f, 57f));
            // El árbol de las campanillas junto al puente: se ve desde el principio del camino.
            PlaceTree(forest, new Vector3(-15.5f, 0f, -38.5f), 2.2f);
        }

        // ---------- S00–S01: entrada, Mora y puente ----------

        static void BuildEntrance(Transform world, DialogueRunner runner)
        {
            Transform entrance = Group("Entrada", world);

            // Las piedras blancas, el bosque y los hitos del camino: BuildSendero.
            BuildSendero(world);

            BuildWelcome(entrance);

            Transform mora = Group("Mora (entrada)", entrance);
            BuildMora(mora, runner, new Vector3(-2.6f, 0f, -34.9f), 215f, MoraEntranceDialogue(), "Mora");
            Gate(entrance, mora.gameObject, hiddenFrom: "llegada_plaza");

            Hint(entrance, "Ayuda: correr", TutorialHint.Action.Run, "Mantén para correr", new Vector3(20.5f, 0.6f, -136f), new Vector3(7f, 1.2f, 8f));
            Hint(entrance, "Ayuda: cuaderno", TutorialHint.Action.Notebook, "Cuaderno: objetivo y carta de Nara", new Vector3(1.5f, 0.6f, -38.5f), new Vector3(7f, 1.2f, 7f));

            // Puente A: el de la llegada, con dos tablones que faltan (C01.02). El río corre de este a oeste.
            ItemDefinition plank = PlankItem();
            BuildPlankBridge(entrance, BridgeA, 4.6f, RiverTop * 2f, Id("puente_arroyo"), plank);
            Transform bridge = entrance.Find("Puente");
            // El tablón caído flota en el agua, bajo el puente.
            bridge.Find("Hueco visible/Tablón caído").localPosition = new Vector3(0.9f, WaterLevel + 0.03f, 0.5f);
            Kit("Puente_Llegada", bridge, Vector3.zero);
            Blocker("Tablero (colisión)", bridge, new Vector3(0f, 0.03f, 0f), new Vector3(1.24f, 0.1f, 5.2f));
            BridgeRails(bridge, 2.6f, 0.62f, alongZ: true);
            BuildPlankPickup(entrance, "Tabla 1", Id("tabla_1"), plank, new Vector3(2.3f, 0.03f, -40.6f), 25f);
            // La segunda, junto al mojón roto, dentro del encuentro de la Corteza (BuildSenderoArena): no se coge sin
            // que salga la Corteza. Aparece cuando Mora ha contado lo de las tablas, que es cuando el encuentro se arma;
            // así no se puede coger antes por un claro tranquilo y saltarse el combate.
            BuildPlankPickup(entrance, "Tabla 2", Id("tabla_2"), plank, SenderoPlank, 60f);
            Gate(entrance, entrance.Find("Tabla 2").gameObject, shownFrom: "mora_entrada", hiddenFrom: Id("tabla_2"));

            // El arco de raíces abierto: umbral de Valdara. Setos bajos a los lados cierran el claro.
            Transform arch = Group("Arco de la entrada", entrance);
            arch.localPosition = EntranceArch;
            Kit("Arco_Entrada", arch, Vector3.zero);
            foreach (float x in new[] { -2.15f, 2.15f })
            {
                var leg = arch.gameObject.AddComponent<CapsuleCollider>();
                leg.center = new Vector3(x, 1f, 0f);
                leg.radius = 0.55f;
                leg.height = 2.4f;
            }
            var archLight = new GameObject("Luz del arco").AddComponent<Light>();
            archLight.transform.SetParent(arch, false);
            archLight.transform.localPosition = new Vector3(0f, 2.6f, -0.3f);
            archLight.type = LightType.Point;
            archLight.color = new Color(1f, 0.74f, 0.45f);
            archLight.range = 5f;
            archLight.intensity = 1.4f;
            // Lindes del claro: matorral, piedras y algún árbol, irregulares; por dentro, un bloqueo continuo.
            Transform pass = Group("Lindes del claro", entrance);
            Thicket(pass, "Linde oeste", 1, new Vector3(-9.9f, 0f, -29.8f), new Vector3(-10.5f, 0f, -24f), new Vector3(-9.7f, 0f, -18.5f),
                new Vector3(-10.3f, 0f, -13.6f), new Vector3(-9.3f, 0f, -11.4f));
            Thicket(pass, "Linde este", 2, new Vector3(3.6f, 0f, -29.9f), new Vector3(4.4f, 0f, -24.6f), new Vector3(3.9f, 0f, -19f),
                new Vector3(4.5f, 0f, -14.2f), new Vector3(3.8f, 0f, -11.4f));
            Thicket(pass, "Linde del arco (oeste)", 3, new Vector3(-10.4f, 0f, EntranceArch.z), new Vector3(-7.6f, 0f, EntranceArch.z));
            Thicket(pass, "Linde del arco (este)", 4, new Vector3(-2.4f, 0f, EntranceArch.z), new Vector3(4.4f, 0f, EntranceArch.z));
        }

        /// <summary>
        /// Bienvenida (C01.04): al cruzar el arco, la pantalla se funde a negro, el gato pasa a su sitio en el camino y
        /// la cámara recorre la aldea como un dron (VillageFlyover): bajo el arco de raíces, entre los estandartes de la
        /// plaza, junto al pozo y rozando el toldo del puesto de frutas; entre la casa comunal y la casita, a ras del río
        /// junto a la rueda del molino; sube por encima del molino, rodea en espiral el árbol de la biblioteca hasta
        /// asomar por encima de su copa y vuelve sobre la aldea hasta el gato, fundiéndose con la isométrica sin corte.
        /// </summary>
        static void BuildWelcome(Transform entrance)
        {
            Transform welcome = Group("Bienvenida a Valdara", entrance);
            // Disparador de linde a linde, justo pasado el arco (ahí vuelve la isométrica: la zona TER del sendero acaba
            // en z ≈ −25,6): una franja de 4,4 m. El vuelo espera a que la cámara esté quieta en isométrica.
            float from = EntranceArch.z + 1.2f, to = WelcomeLanding.z - 6f;
            var welcomeBox = welcome.gameObject.AddComponent<BoxCollider>();
            welcomeBox.isTrigger = true;
            welcomeBox.center = new Vector3(EntranceArch.x + 1.5f, 1.5f, (from + to) / 2f);
            welcomeBox.size = new Vector3(15f, 3f, to - from);

            var flyover = welcome.gameObject.AddComponent<VillageFlyover>();
            GameObject theCat = Object.FindAnyObjectByType<CatMotor>().gameObject;
            SetRef(flyover, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(flyover, "player", theCat.GetComponent<CatMotor>());
            SetRef(flyover, "input", theCat.GetComponent<PlayerInputReader>());
            SetRef(flyover, "skyMaterial", FlightSkyMaterial());

            // Dónde queda el gato: sobre el camino, seis metros dentro del tramo de entrada, mirando a la plaza. En
            // isométrica no lo tapa ninguna copa ni el arco (la copa del arce alto del sendero tapa el camino desde
            // z ≈ −21 hacia el arco).
            Set(flyover, "landing", p => p.vector3Value = OnGround(WelcomeLanding) + Vector3.up * 0.05f);
            SetFloat(flyover, "landingYaw", 8f);
            ApplyWelcomeRoute(flyover);
            SetRef(flyover, "titleFont", TitleFont());
            SetRef(flyover, "smallCapsFont", SmallCapsFont());
            SetRef(flyover, "italicFont", ItalicFont());
        }

        /// <summary>Donde queda el gato al acabar la bienvenida: en el camino del arco a la plaza.</summary>
        static readonly Vector3 WelcomeLanding = new Vector3(-2f, 0f, -15f);

        /// <summary>
        /// Recorrido del dron: cada punto con su velocidad (los segundos salen de la distancia y de la velocidad media del
        /// tramo, así acelera y frena sin tirones), cuánto mira a su detalle, el campo visual y cuánto baja la mirada. El
        /// último tramo, hasta el encuadre que mira al gato (24 m, rumbo 55°, 38° hacia abajo), frena hasta parar.
        /// Comprobado contra la geometría dibujada con BienvenidaReview.CheckFlight.
        /// </summary>
        static (Vector3 at, float speed, float aim, Vector3 look, float fov, float tilt)[] WelcomeRoute()
        {
            // Hitos con las posiciones del constructor: el pozo en el origen, el puesto de frutas (BuildPlazaProps), la
            // rueda del molino (WheelCenter) y el árbol de la biblioteca (LibraryCenter).
            Vector3 well = new Vector3(0f, 1.3f, 0f);
            Vector3 stall = new Vector3(-8.1f, 1.0f, 3.8f);
            Vector3 wheel = WheelCenter + new Vector3(0f, 1.6f, 0.4f);
            // La puerta de la biblioteca mira al suroeste (LibraryYaw): se mira a ella y al tronco por debajo de la copa.
            Vector3 door = LibraryCenter + Quaternion.Euler(0f, LibraryYaw, 0f) * new Vector3(0f, 2.6f, -3.2f);
            Vector3 trunk = LibraryCenter + new Vector3(0f, 5f, 0f);
            // Al subir junto a la copa se mira al sureste, a través de ella: al asomar aparece la aldea detrás.
            Vector3 beyond = new Vector3(-22f, 12f, 28f);
            Vector3 crownTop = new Vector3(-30f, 21f, 33f);
            Vector3 village = new Vector3(-12f, 4f, 8f);
            Vector3 cat = WelcomeLanding + new Vector3(0f, 0.5f, 0f);
            Vector3 none = Vector3.zero;
            return new[]
            {
                // Bajo el arco de raíces, a la altura de un gato que levanta la vista, y por el camino hasta la plaza,
                // pasando junto al gato (ya en su sitio).
                (new Vector3(-5f, 1.9f, -34.6f), 5.5f, 0f, none, 56f, 4f),
                (new Vector3(-5f, 1.95f, -31.2f), 5.8f, 0f, none, 56f, 4f),
                (new Vector3(-5f, 1.78f, -28.4f), 6.5f, 0f, none, 56f, 2f),
                (new Vector3(-5f, 1.45f, -26.6f), 7f, 0f, none, 56f, 0f),
                (new Vector3(-3.9f, 2.3f, -19.5f), 9.5f, 0f, none, 52f, 6f),
                (new Vector3(-3.4f, 2.4f, -14.6f), 9.5f, 0f, none, 52f, 6f),
                // Entre los dos estandartes de la entrada de la plaza.
                (new Vector3(0.2f, 2.25f, -10.4f), 8f, 0.2f, well, 50f, 6f),
                // Junto al pozo, por su lado oeste, mirándolo.
                (new Vector3(-3f, 2.9f, -3.6f), 7f, 0.6f, well, 48f, 10f),
                // El puesto de frutas de cerca, rozando el toldo.
                (new Vector3(-4.9f, 2.5f, 0.7f), 6.5f, 0.8f, stall, 46f, 10f),
                (new Vector3(-6f, 2.25f, 4.6f), 7f, 0.7f, stall, 46f, 8f),
                // Sube hacia el norte entre la casa comunal y la casita del noroeste, y por encima del frutal.
                (new Vector3(-7.4f, 3.9f, 10.4f), 10f, 0.1f, stall, 50f, 6f),
                (new Vector3(-10.2f, 5.4f, 19f), 13f, 0f, wheel, 52f, 6f),
                (new Vector3(-5.6f, 7.4f, 30f), 13f, 0f, wheel, 52f, 10f),
                (new Vector3(3.2f, 4.6f, 36.2f), 11f, 0.25f, wheel, 50f, 12f),
                // Vira a la izquierda y baja al río; pasa a ras del agua junto a la rueda del molino, que queda a la derecha.
                (new Vector3(2.6f, 1.65f, 39.9f), 8f, 0.6f, wheel, 48f, 0f),
                (new Vector3(-1.9f, 1.5f, 39.7f), 7.5f, 0.15f, wheel, 50f, 0f),
                // Sube por encima del árbol del río, apartándose del molino, hacia la biblioteca.
                (new Vector3(-6.2f, 2.4f, 38.8f), 9f, 0f, door, 52f, 0f),
                (new Vector3(-11f, 6.2f, 37f), 11f, 0f, door, 52f, 4f),
                (new Vector3(-19f, 7.4f, 35.5f), 13f, 0.15f, door, 52f, 6f),
                // Biblioteca: por debajo de la copa, alrededor del tronco y su puerta...
                (new Vector3(-31f, 5.4f, 31f), 11f, 0.5f, door, 50f, 4f),
                (new Vector3(-38.5f, 4.5f, 33f), 8.5f, 0.8f, door, 48f, 2f),
                (new Vector3(-46.2f, 4.6f, 35.8f), 8f, 0.85f, trunk, 48f, 2f),
                // ...sale por el oeste y sube junto a la copa hasta asomar por encima: detrás, la aldea entera.
                (new Vector3(-52.5f, 7.5f, 39.5f), 8f, 0.85f, crownTop, 48f, 2f),
                (new Vector3(-53.5f, 14.5f, 44.5f), 9f, 0.92f, crownTop, 50f, 2f),
                (new Vector3(-47.5f, 22.5f, 46.5f), 9.5f, 0.8f, beyond, 52f, 4f),
                (new Vector3(-37.5f, 24f, 38f), 13f, 0.4f, village, 52f, 14f),
                // Vista de conjunto: vuelve sobre el oeste de la aldea, con el pueblo a la izquierda, y baja hacia el gato.
                (new Vector3(-30f, 22f, 20f), 18f, 0f, cat, 52f, 10f),
                (new Vector3(-22f, 18f, -15f), 16f, 0.45f, cat, 46f, 12f),
            };
        }

        /// <summary>
        /// Pone el recorrido, los segundos y los rótulos en la bienvenida. Se puede volver a aplicar a la escena abierta
        /// (sin reconstruir Valdara) para probar cambios del recorrido: SandboxBuilder.ApplyWelcomeRoute().
        /// </summary>
        static void ApplyWelcomeRoute(VillageFlyover flyover)
        {
            var route = WelcomeRoute();
            const float approachDistance = 24f, approachYaw = 55f, approachPitch = 38f;
            var times = new float[route.Length];
            for (int i = 1; i < route.Length; i++)
                times[i] = times[i - 1] + Vector3.Distance(route[i - 1].at, route[i].at) / ((route[i - 1].speed + route[i].speed) / 2f);
            // Último tramo: frena de su velocidad a cero (velocidad media, la mitad).
            Vector3 focus = OnGround(WelcomeLanding) + new Vector3(0f, 0.5f, 0f);
            Vector3 approach = focus - Quaternion.Euler(approachPitch, approachYaw, 0f) * Vector3.forward * approachDistance;
            var last = route[route.Length - 1];
            float seconds = times[route.Length - 1] + Vector3.Distance(last.at, approach) / (last.speed / 2f);
            Set(flyover, "waypoints", prop =>
            {
                prop.arraySize = route.Length;
                for (int i = 0; i < route.Length; i++)
                {
                    SerializedProperty w = prop.GetArrayElementAtIndex(i);
                    w.FindPropertyRelative("position").vector3Value = route[i].at;
                    w.FindPropertyRelative("lookAt").vector3Value = route[i].aim > 0f ? route[i].look : route[i].at + Vector3.forward;
                    w.FindPropertyRelative("time").floatValue = times[i];
                    w.FindPropertyRelative("aim").floatValue = route[i].aim;
                    w.FindPropertyRelative("fieldOfView").floatValue = route[i].fov;
                    w.FindPropertyRelative("tilt").floatValue = route[i].tilt;
                }
            });
            SetFloat(flyover, "seconds", seconds);
            SetFloat(flyover, "settleSeconds", 2f);
            SetFloat(flyover, "approachDistance", approachDistance);
            SetFloat(flyover, "approachYaw", approachYaw);
            SetFloat(flyover, "approachPitch", approachPitch);
            SetFloat(flyover, "approachFieldOfView", 34f);

            // Rótulos de lugar: cuando la cámara llega a cada sitio (segundos del punto que lo enseña).
            float T(int i) => times[i];
            var captions = new (string text, float from, float to)[]
            {
                ("La plaza", T(6) - 0.2f, T(9) + 0.4f),
                ("El molino", T(13) - 0.2f, T(16) + 0.6f),
                ("La biblioteca", T(19) - 0.3f, T(24)),
            };
            Set(flyover, "places", prop =>
            {
                prop.arraySize = captions.Length;
                for (int i = 0; i < captions.Length; i++)
                {
                    SerializedProperty c = prop.GetArrayElementAtIndex(i);
                    c.FindPropertyRelative("text").stringValue = captions[i].text;
                    c.FindPropertyRelative("from").floatValue = captions[i].from;
                    c.FindPropertyRelative("to").floatValue = captions[i].to;
                }
            });
        }

        /// <summary>Vuelve a poner el recorrido de la bienvenida en la escena abierta (pruebas del recorrido).</summary>
        public static string ApplyWelcomeRoute()
        {
            var flyover = Object.FindAnyObjectByType<VillageFlyover>();
            if (flyover == null) return "no hay bienvenida en la escena";
            ApplyWelcomeRoute(flyover);
            EditorSceneManager.MarkSceneDirty(flyover.gameObject.scene);
            return $"recorrido aplicado: {flyover.Seconds:0.0} s";
        }

        /// <summary>Cielo del vuelo (Skybox/Panoramic): VillageFlyover le pone el degradado con los colores de la hora.</summary>
        static Material FlightSkyMaterial()
        {
            string path = Root + "/Materials/Cielo del vuelo.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            Shader shader = Shader.Find("Skybox/Panoramic");
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader) material.shader = shader;
            material.SetFloat("_Mapping", 1f);
            material.EnableKeyword("_MAPPING_LATITUDE_LONGITUDE_LAYOUT");
            material.DisableKeyword("_MAPPING_6_FRAMES_LAYOUT");
            material.SetFloat("_ImageType", 0f);
            material.SetFloat("_MirrorOnBack", 0f);
            material.SetFloat("_Layout", 0f);
            material.SetFloat("_Exposure", 1f);
            material.SetColor("_Tint", new Color(0.5f, 0.5f, 0.5f, 0.5f));
            EditorUtility.SetDirty(material);
            return material;
        }

        static DialogueAsset MoraEntranceDialogue() => Dialogue("Mora_Entrada",
            Node("inicio", next: "menu", setFlag: "mora_entrada", lines: new[]
            {
                Line("", "Ayer juraría que este puente era más largo."),
                Line("Tú", "¿Y hoy?"),
                Line("", "Hoy prefiero cruzarlo antes de discutir con él. La corriente se llevó dos tablas; si las encuentras, encajan en su sitio."),
            }),
            Node("menu", choices: new[]
            {
                Choice("¿Conoces a Nara?", "nara"),
                Choice("¿Qué hay al otro lado?", "valdara"),
                Choice("Voy a por las tablas.", ""),
            }),
            Node("nara", next: "menu", setFlag: "pista_lira", lines: new[]
            {
                Line("Tú", "Busco a Nara, mi abuela. ¿La conoces?"),
                Line("", "Nara… No me suena. Pero ese emblema de tu carta es de los campaneros."),
            }),
            Node("valdara", next: "menu", lines: new[]
            {
                Line("", "Valdara. Pasado el arco de raíces y el claro está la plaza; te espero allí."),
                Line("", "Si algo te sale al paso por el camino, no corras hacia ello. Míralo primero."),
            }));

        // ---------- S03–S04: plaza, Pip y Mora ----------

        static void BuildPlaza(Transform world, DialogueRunner runner, Transform player)
        {
            Transform plaza = Group("Plaza", world);
            // Anillos de losas en torno al pozo (textura «Losas de plaza», centrada en el origen del disco).
            Part(PrimitiveType.Cylinder, "Losas", plaza, new Vector3(0f, 0.007f, 0f), new Vector3(19f, 0.006f, 19f), Mat("Losas de plaza", new Color(0.62f, 0.6f, 0.55f)));
            // Cenefa más oscura en el borde y alrededor del pozo.
            Material border = Mat("Borde de plaza", new Color(0.47f, 0.45f, 0.42f));
            Part(PrimitiveType.Cylinder, "Borde de la plaza", plaza, new Vector3(0f, 0.0055f, 0f), new Vector3(19.9f, 0.006f, 19.9f), border);
            Part(PrimitiveType.Cylinder, "Anillo del pozo", plaza, new Vector3(0f, 0.009f, 0f), new Vector3(5.2f, 0.006f, 5.2f), border);

            // El soporte comunitario: dos raíces blancas señalan los dos lugares que se pueden proteger.
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            // El soporte es el pozo de la plaza (kit): la piedra del ancla flota bajo su tejadillo.
            Solid(Primitive(PrimitiveType.Cylinder, "Soporte de la aldea", plaza, new Vector3(0f, 1f, 0f), new Vector3(1.7f, 1f, 1.7f), null));
            Kit("Pozo", plaza, Vector3.zero);
            Part(PrimitiveType.Sphere, "Piedra del ancla", plaza, new Vector3(0f, 1.15f, 0f), new Vector3(0.4f, 0.4f, 0.4f), white);
            Strip("Raíz hacia la pasarela", plaza, new Vector3(-0.4f, 0f, 0.4f), new Vector3(-5.6f, 0f, 7.6f), 0.12f, white, 0.03f);
            Strip("Raíz hacia el depósito", plaza, new Vector3(0.4f, 0f, 0.4f), new Vector3(6.2f, 0f, 5.6f), 0.12f, white, 0.03f);
            // Acceso cerrado bajo el pozo (C10.05): una tapa que todavía no se abre.
            Kit("Tapa_Pozo", plaza, new Vector3(0f, 0f, -1.75f), 15f);

            Transform arrival = Group("Llegada a la plaza", plaza);
            arrival.localPosition = new Vector3(0f, 1f, -8.6f);
            var arrivalVolume = arrival.gameObject.AddComponent<BoxCollider>();
            arrivalVolume.isTrigger = true;
            arrivalVolume.size = new Vector3(19f, 2f, 4f);
            var trigger = arrival.gameObject.AddComponent<FlagTrigger>();
            SetRef(trigger, "player", player);
            SetString(trigger, "flag", "llegada_plaza");

            // Mora trabaja junto a su mesa de mapas, en el borde este; el centro queda libre.
            Transform mora = Group("Mora (plaza)", plaza);
            BuildMora(mora, runner, new Vector3(7.9f, 0f, -0.4f), -110f, MoraPlazaDialogue(), "Mora");
            Gate(plaza, mora.gameObject, shownFrom: "llegada_plaza", hiddenFrom: "molino_restaurado");
            Prop(plaza, "Mesa_Mapas", new Vector3(8.3f, 0f, 1.2f), 90f, new Vector3(1.3f, 0.55f, 0.8f));

            // Pip lleva flores a la plaza por la tarde (C01.04, C02.02).
            Transform pip = BuildRabbit(plaza, "Pip (tarde)", new Vector3(-2.8f, 0f, -3.8f), 160f,
                Mat("Pip pelaje", new Color(0.72f, 0.6f, 0.5f)), Mat("Cinta violeta", new Color(0.55f, 0.3f, 0.75f), emissive: true));
            Material petals = Mat("Flores", new Color(0.95f, 0.75f, 0.3f), emissive: true);
            for (int i = 0; i < 3; i++)
                Part(PrimitiveType.Sphere, "Flor", pip, new Vector3(0.14f + i * 0.05f, 0.45f + i * 0.04f, 0.12f), new Vector3(0.07f, 0.07f, 0.07f), petals);
            AddTalker(pip, "Pip", Dialogue("Pip_Plaza",
                Node("inicio", setFlag: "pip_conocido", giveItem: Item("Cinta", "cinta", "cinta violeta", "cintas violetas"), lines: new[]
                {
                    Line("", "¿Tú traes la campanilla? Mora dice que vienes de fuera."),
                    Line("Tú", "Busco a mi abuela, Nara."),
                    Line("", "No conozco a ninguna Nara… Pero toma: una cinta violeta. Así me distinguirás entre los de la plaza."),
                    Line("", "Vivo con mi padre, Elio, en la casa de las flores, al este. Y Brumo tiene una cabaña para viajeros al oeste: dile que vas de mi parte."),
                })), runner);
            Gate(plaza, pip.gameObject, hiddenFrom: "noche");
        }

        static DialogueAsset MoraPlazaDialogue() => Dialogue("Mora_Plaza",
            Node("inicio", next: "menu", lines: new[]
            {
                Line("", "Esto es Valdara. La cabaña de Brumo está al oeste; el molino, al norte, en la otra orilla del río."),
            }),
            Node("menu", choices: new[]
            {
                Choice("Quiero proteger un lugar.", "arraigo"),
                Choice("¿Conoces a Nara?", "nara"),
                Choice("¿Resistió lo que protegí?", "atajo", requiresFlag: "ancla/eleccion/valdara.ancla_atajo"),
                Choice("¿Resistió lo que protegí?", "deposito", requiresFlag: "ancla/eleccion/valdara.ancla_deposito"),
                Choice("Ayer aquí vivían Pip y Elio.", "explanada", requiresFlag: "amanecer"),
                Choice("Nada más, gracias.", ""),
            }),
            // C02.03: el soporte portátil, su capacidad y el vínculo presente de Mora.
            Node("arraigo", next: "menu", setFlag: "mora_vinculo", giveItem: Item("Soporte", "soporte", "soporte portátil", "soportes portátiles"), lines: new[]
            {
                Line("", "Este soporte puede sostener uno de dos lugares esta noche: la pasarela del molino o el depósito."),
                Line("", "La pasarela es el paso corto al molino; sin ella hay que dar la vuelta por el puente de piedra. En el depósito guardo provisiones para las expediciones."),
                Line("", "Yo uso los dos, así que cuenta conmigo para confirmarlo. Antes de elegir, lee su ficha testigo."),
            }),
            Node("nara", next: "menu", setFlag: "pista_lira", lines: new[]
            {
                Line("", "Nara… No me suena. Pero el emblema de tu carta es de los campaneros. Lira, en la biblioteca, sabrá más."),
            }),
            Node("atajo", next: "menu", lines: new[]
            {
                Line("", "La pasarela sigue en pie. Esta mañana la he cruzado sin pensarlo, como siempre."),
            }),
            Node("deposito", next: "menu", lines: new[]
            {
                Line("", "El depósito aguantó. Hay un lote de provisiones esperándote dentro: úsalo bien."),
            }),
            Node("explanada", next: "menu", lines: new[]
            {
                Line("Tú", "Ayer, al este de la plaza, había una casa."),
                Line("", "Yo no lo recuerdo. Pero en mi mapa hay una marca que no sé de quién es."),
            }));

        // ---------- S03: la cabaña de Brumo ----------

        static Transform BuildCabin(Transform world, DialogueRunner runner)
        {
            // La puerta da al sur, a su patio; el camino llega desde la carpintería. Leñera al oeste y porche.
            Transform cabin = BuildHouse(world, "Cabaña de Brumo", CabinCenter, 0f);
            Smoke(cabin, new Vector3(1.2f, 4.3f, 0.75f), 0.9f);
            Transform shed = Group("Leñera", cabin);
            shed.gameObject.AddComponent<IsoOccluder>();
            Kit("Cabana_Lenera", shed, new Vector3(-2.35f, 0f, 0f));
            Blocker("Leñera (bloqueo)", shed, new Vector3(-3.4f, 0.75f, 0f), new Vector3(2.1f, 1.5f, 3.7f));
            Kit("Cabana_Porche", cabin.Find("Fachada y tejado"), new Vector3(0f, 0f, -1.75f));
            foreach (float x in new[] { -0.95f, 0.95f })
                Blocker("Poste del porche (bloqueo)", cabin, new Vector3(x, 0.8f, -2.67f), new Vector3(0.14f, 1.6f, 0.14f));
            BuildHouseZone(cabin);
            BuildWitnessBox(cabin, Item("Cinta", "cinta", "cinta violeta", "cintas violetas"), "Elige qué proteger con el soporte de Mora: el atajo de la pasarela o el depósito.");
            BuildBed(cabin);

            Transform brumo = BuildBadger(world, "Brumo", new Vector3(-26.3f, 0f, 2.2f), 110f);
            AddTalker(brumo, "Brumo", Dialogue("Brumo",
                Node("inicio", next: "menu", setFlag: "brumo_conocido", giveItem: Item("Farol", "farol", "farol", "faroles"), lines: new[]
                {
                    Line("", "Así que tú traes la campanilla. Pasa: la cama ya sirve y el techo aguanta."),
                    Line("", "Cuelga este farol junto a la puerta. De noche te traerá de vuelta."),
                }),
                Node("menu", choices: new[]
                {
                    Choice("¿Qué es esa caja?", "caja"),
                    Choice("Brumo, ¿te acuerdas de Pip?", "pip", requiresFlag: "amanecer"),
                    Choice("Hasta luego.", ""),
                }),
                Node("caja", next: "menu", lines: new[]
                {
                    Line("", "Una caja de testigos. El recuerdo de alguien puede fallar. Por eso guardamos también una prueba."),
                    Line("", "Pon dentro algo que te hayan dado hoy y haz sonar la campanilla."),
                }),
                Node("pip", next: "menu", setFlag: "brumo_mapa", lines: new[]
                {
                    Line("", "¿Pip? No… No me suena."),
                    Line("Tú", "Mira la cinta. Está registrada en tu caja."),
                    Line("", "La firma es real. Lo que protegiste resistió. La raíz del este falló más allá de este soporte."),
                    Line("", "Si alguien lo sacó de su sitio, el molino lo sabrá: guarda los caminos de la aldea. Te lo marco en el mapa, al norte."),
                })), runner);

            // Colocar el farol (C02.01): un gancho junto a la puerta.
            Transform hook = Group("Gancho del farol", world);
            hook.localPosition = CabinCenter + new Vector3(2.05f, 0f, -2.6f);
            Material iron = Mat("Hierro", new Color(0.3f, 0.3f, 0.33f));
            Primitive(PrimitiveType.Cylinder, "Poste", hook, new Vector3(0f, 0.55f, 0f), new Vector3(0.07f, 0.55f, 0.07f), iron);
            Transform empty = Group("Gancho vacío", hook);
            Part(PrimitiveType.Cube, "Gancho", empty, new Vector3(0.1f, 1.05f, 0f), new Vector3(0.2f, 0.03f, 0.03f), iron);
            Transform lit = Group("Farol colgado", hook);
            Part(PrimitiveType.Cube, "Farol", lit, new Vector3(0.15f, 0.95f, 0f), new Vector3(0.14f, 0.18f, 0.14f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
            var glow = new GameObject("Luz del farol").AddComponent<Light>();
            glow.transform.SetParent(lit, false);
            glow.transform.localPosition = new Vector3(0.15f, 1f, 0f);
            glow.type = LightType.Point;
            glow.color = new Color(1f, 0.72f, 0.4f);
            glow.range = 5f;
            glow.intensity = 2.5f;
            Transform point = Group("Punto de interacción", hook);
            point.localPosition = new Vector3(0f, 0.6f, 0f);
            var spot = hook.gameObject.AddComponent<RepairSpot>();
            SetString(spot, "persistentId", Id("gancho_farol"));
            SetString(spot, "verb", "Colgar");
            SetString(spot, "label", "farol");
            SetRef(spot, "requiredItem", Item("Farol", "farol", "farol", "faroles"));
            SetFloat(spot, "holdSeconds", 0.3f);
            SetRef(spot, "brokenVisual", empty.gameObject);
            SetRef(spot, "repairedVisual", lit.gameObject);
            SetRef(spot, "point", point);
            return cabin;
        }

        static Transform BuildBadger(Transform parent, string name, Vector3 position, float yaw)
        {
            // Tejón robusto (§3: Brumo), un poco más alto que el gato.
            Material grey = Mat("Brumo pelaje", new Color(0.45f, 0.45f, 0.47f));
            Material white = Mat("Mora crema", new Color(0.95f, 0.88f, 0.75f));
            Material dark = Mat("Mora oscuro", new Color(0.18f, 0.12f, 0.1f));
            Transform badger = Group(name, parent);
            badger.localPosition = position;
            badger.localRotation = Quaternion.Euler(0f, yaw, 0f);
            Part(PrimitiveType.Capsule, "Cuerpo", badger, new Vector3(0f, 0.42f, 0f), new Vector3(0.42f, 0.3f, 0.34f), grey);
            Part(PrimitiveType.Sphere, "Cabeza", badger, new Vector3(0f, 0.86f, 0.04f), new Vector3(0.28f, 0.24f, 0.3f), grey);
            Part(PrimitiveType.Cube, "Franja", badger, new Vector3(0f, 0.95f, 0.08f), new Vector3(0.07f, 0.05f, 0.28f), white);
            Part(PrimitiveType.Sphere, "Hocico", badger, new Vector3(0f, 0.82f, 0.2f), new Vector3(0.1f, 0.08f, 0.12f), white);
            Part(PrimitiveType.Sphere, "Nariz", badger, new Vector3(0f, 0.83f, 0.27f), new Vector3(0.04f, 0.04f, 0.04f), dark);
            Part(PrimitiveType.Cube, "Delantal", badger, new Vector3(0f, 0.4f, 0.17f), new Vector3(0.3f, 0.36f, 0.02f), Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f)));
            var capsule = badger.gameObject.AddComponent<CapsuleCollider>();
            capsule.center = new Vector3(0f, 0.5f, 0f);
            capsule.height = 1f;
            capsule.radius = 0.25f;
            return badger;
        }

        // ---------- S04 y S07: la elección de arraigo ----------

        static void BuildChoiceSites(Transform world, CameraDirector director, AnchorChoiceView view)
        {
            Transform area = Group("Arraigo", world);
            ItemDefinition support = Item("Soporte", "soporte", "soporte portátil", "soportes portátiles");

            // Atajo: la pasarela del molino (C). Si no se protege, las raíces la cubren y bloquean. El
            // tablero y las barandillas son de las dos variantes: el bloqueo de raíces es lo que cierra el paso.
            Transform variantRoot = Group("Pasarela (variantes)", area);
            variantRoot.SetLocalPositionAndRotation(Footbridge, Quaternion.Euler(0f, 90f, 0f));
            Transform clear = Group("Pasarela", variantRoot);
            Kit("Pasarela_Molino", clear, Vector3.zero);
            Blocker("Tablero (colisión)", variantRoot, Vector3.zero, new Vector3(7.4f, 0.1f, 1.36f));
            BridgeRails(variantRoot, 3.4f, 0.72f);
            Transform roots = Group("Raíces sobre la pasarela", variantRoot);
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            Kit("Pasarela_Molino", roots, Vector3.zero);
            for (int i = 0; i < 7; i++)
                Part(PrimitiveType.Capsule, "Raíz", roots, new Vector3(-1.5f + i * 0.5f, 0.25f + (i % 2) * 0.15f, -0.35f + (i % 3) * 0.35f), new Vector3(0.14f, 0.9f, 0.14f), white,
                    Quaternion.Euler(90f, 70f + 25f * (i - 3), 20f * (i % 2)));
            Blocker("Raíces (bloqueo)", roots, new Vector3(0f, 0.6f, 0f), new Vector3(3f, 1.2f, 1.4f));
            roots.gameObject.SetActive(false);
            var footbridgeVariant = variantRoot.gameObject.AddComponent<SectorVariant>();
            SetRef(footbridgeVariant, "present", clear.gameObject);
            SetRef(footbridgeVariant, "affected", roots.gameObject);

            InspectionPoint fichaFootbridge = BuildFicha(area, director, "Ficha testigo de la pasarela", Footbridge + new Vector3(2.3f, 0f, -4.4f),
                Id("ficha_pasarela"), "ficha de la pasarela",
                "«Pasarela del molino. La cruzan cada día Mora y los vecinos que suben al molino».",
                Evidence("FichaPasarela", "ficha_pasarela", "Ficha testigo de la pasarela",
                    "Placa grabada junto a la pasarela del molino: el paso corto sobre el río que usan Mora y los vecinos cada día.",
                    Provenance.ProtectedAnchor),
                "Junto a la pasarela del molino");
            BuildSite(area, view, support, fichaFootbridge, footbridgeVariant, Id("ancla_atajo"), "atajo de la pasarela", Footbridge + new Vector3(-2.3f, 0f, -4.4f),
                "conservas el paso corto al molino por la pasarela.",
                "al amanecer las raíces cubrirán la pasarela; habrá que ir por el puente de piedra, junto al depósito.",
                "La pasarela resistió la noche: el paso corto al molino sigue abierto.",
                "Las raíces blancas cubren la pasarela. El puente de piedra, junto al depósito, sigue llevando al molino.");

            // Depósito: junto al camino del puente de piedra (D). Se abre hacia el oeste, hacia el camino.
            Transform shed = Group("Depósito", area);
            shed.SetLocalPositionAndRotation(DepositCenter, Quaternion.Euler(0f, 90f, 0f));
            shed.localScale = Vector3.one * 1.25f;
            Transform front = Group("Fachada y tejado", shed);
            front.gameObject.AddComponent<IsoOccluder>();
            // Dibujo del kit; las cajas quedan como colisión.
            Solid(Box("Frente izq.", front, new Vector3(-1.5f, 0.8f, -1.5f), new Vector3(1f, 1.6f, 0.15f), null));
            Solid(Box("Frente der.", front, new Vector3(1.5f, 0.8f, -1.5f), new Vector3(1f, 1.6f, 0.15f), null));
            Solid(Box("Tejado", front, new Vector3(0f, 1.8f, 0f), new Vector3(4.6f, 0.2f, 3.8f), null));
            Kit("Deposito_Fachada", front, Vector3.zero);
            Transform back = Group("Muros traseros", shed);
            back.gameObject.AddComponent<IsoOccluder>();
            Solid(Box("Pared trasera", back, new Vector3(0f, 0.8f, 1.5f), new Vector3(4f, 1.6f, 0.15f), null));
            Solid(Box("Pared izq.", back, new Vector3(-2f, 0.8f, 0f), new Vector3(0.15f, 1.6f, 3f), null));
            Solid(Box("Pared der.", back, new Vector3(2f, 0.8f, 0f), new Vector3(0.15f, 1.6f, 3f), null));
            Kit("Deposito_Trasera", back, Vector3.zero);
            Transform contents = Group("Contenido", shed);
            contents.localPosition = new Vector3(0f, 0f, 0.4f);
            SectorVariant depositVariant = BuildDepositContents(contents, Id("lote_deposito"));

            InspectionPoint fichaDeposit = BuildFicha(area, director, "Ficha testigo del depósito", DepositCenter + new Vector3(-2.4f, 0f, 1.7f),
                Id("ficha_deposito"), "ficha del depósito",
                "«Depósito del puente de piedra. Mora guarda aquí provisiones para las expediciones».",
                Evidence("FichaDepositoValdara", "ficha_deposito_valdara", "Ficha testigo del depósito",
                    "Placa grabada en el depósito del puente de piedra: Mora guarda aquí las provisiones de las expediciones.",
                    Provenance.ProtectedAnchor),
                "Junto al depósito", 90f);
            BuildSite(area, view, support, fichaDeposit, depositVariant, Id("ancla_deposito"), "depósito", DepositCenter + new Vector3(-2.4f, 0f, -1.7f),
                "conservas un lote de provisiones (sirve también para un soporte auxiliar del molino).",
                "al amanecer el depósito perderá su lote adicional.",
                "El depósito resistió: el lote de provisiones te espera dentro.",
                "Las raíces han entrado en el depósito y el lote se ha perdido. El camino principal sigue igual.");
        }

        /// <summary>Soporte de destino de la elección: el poste es la colisión y el kit, una esfera armilar.</summary>
        static void DressAnchorSites(Transform world)
        {
            foreach (AnchorSite site in world.GetComponentsInChildren<AnchorSite>())
            {
                Transform post = site.transform;
                Solid(post.Find("Poste").gameObject);
                Kit("Soporte_Destino", post, Vector3.zero, post.position.x * 40f);
            }
        }

        // ---------- Elio ----------

        static void BuildElio(Transform world, Transform sector, DialogueRunner runner)
        {
            // Elio aparece brevemente por la tarde, en el patio de su casa (§9.2).
            Transform elio = BuildRabbit(world, "Elio (tarde)", sector.TransformPoint(new Vector3(-1.7f, 0f, -2.6f)), 200f, Mat("Elio pelaje", new Color(0.6f, 0.5f, 0.42f)), null);
            elio.localScale = Vector3.one * 1.2f;
            AddTalker(elio, "Elio", SimpleDialogue("Elio_Puerta",
                Line("", "Pip ha ido a la plaza con flores. Si lo ves, recuérdale que vuelva antes de que oscurezca.")), runner);
            Gate(world, elio.gameObject, hiddenFrom: "noche");
        }

        /// <summary>
        /// Ala de la casa de Pip y Elio, al este de la casa de la puerta: forma parte de la casa presente,
        /// así que desaparece con ella en la explanada (§12.3).
        /// </summary>
        static void BuildPipWing(Transform present)
        {
            Transform wing = Group("Ala de la casa", present);
            wing.localPosition = new Vector3(3.75f, 0f, 0.45f);
            wing.gameObject.AddComponent<IsoOccluder>();
            Solid(Box("Muros", wing, new Vector3(0f, 0.875f, 0f), new Vector3(4.05f, 1.75f, 2.85f), null));
            GableColliders(wing, new Vector3(0f, 3f, 0f), 4.05f, 1.42f, 1.25f, alongX: true);
            Kit("CasaPip_Ala", wing, Vector3.zero);
            Blocker("Cajas de flores (bloqueo)", wing, new Vector3(0f, 0.3f, -1.95f), new Vector3(3.3f, 0.6f, 0.5f));
        }

        // ---------- Objetivos y cierre ----------

        static void BuildRouteProgress(GameObject cat)
        {
            GameObject systems = GameObject.Find("Sistemas");
            var route = systems.AddComponent<RouteProgress>();
            (string key, string label, string objective)[] steps =
            {
                // La Corteza del claro del mojón guarda la segunda tabla: se vence antes de reparar el puente.
                ("mora_entrada", "S00 Mora en la entrada", "Busca dos tablas para el puente: una junto al río y otra en el claro del mojón, camino atrás."),
                (Id("encuentro_corteza"), "S02 Corteza desarmada", "Recoge las tablas que falten y repara el puente."),
                (Id("puente_arroyo"), "S01 puente reparado", "Cruza el puente y el arco de raíces: Valdara está al norte."),
                ("llegada_plaza", "S03 llegada a la plaza", "Conoce a la gente de la plaza."),
                ("pip_conocido", "S03 cinta de Pip", "Busca la cabaña de Brumo, al oeste de la plaza."),
                ("brumo_conocido", "S03 Brumo", "Cuelga el farol junto a la puerta y guarda la cinta de Pip en la caja de testigos."),
                (Id("gancho_farol"), "S03 farol colgado", ""),
                ("prueba_cinta_preservada", "S03 cinta registrada", ""),
                ("mora_vinculo", "S04 soporte de Mora", "Lee las fichas testigo de la pasarela y del depósito, y elige cuál proteger."),
                ("ancla/activada", "S04 lugar protegido", ""),
                ("noche", "S05 despertar", ""),
                (Id("cerradura_pip"), "S05 cerradura", ""),
                ("noche_combate", "S06 combate", ""),
                ("pip_desplazado", "S06 desaparición", ""),
                ("amanecer", "S07 amanecer", ""),
                ("brumo_mapa", "S07 mapa del molino", "Ve al molino, al norte, en la otra orilla. Por el camino, comprueba qué resistió."),
                (Id("molino.puerta"), "S08 puerta del molino", "Busca cómo abrir el cuarto de mantenimiento."),
                (Id("molino.palanca"), "S08 palanca", "Lee el diario de la molinera en el cuarto de mantenimiento."),
                (Id("molino.diario"), "S08 diario", "Repara el soporte del molino, coloca la placa testigo y ordena los tres símbolos como en el diagrama."),
                (Id("molino.simbolos"), "S08 símbolos", "Haz sonar la campanilla junto al soporte."),
                ("molino_restaurado", "S08 restauración", "Recoge la copia de la placa y sal al patio: Mora te espera."),
                ("fin_vista_previa", "S09 fin", "Vista previa completada. Puedes seguir explorando Valdara."),
            };
            Set(route, "steps", p =>
            {
                p.arraySize = steps.Length;
                for (int i = 0; i < steps.Length; i++)
                {
                    SerializedProperty step = p.GetArrayElementAtIndex(i);
                    step.FindPropertyRelative("key").stringValue = steps[i].key;
                    step.FindPropertyRelative("label").stringValue = steps[i].label;
                    step.FindPropertyRelative("objective").stringValue = steps[i].objective;
                }
            });

            GameObject hud = systems.transform.Find("HUD").gameObject;
            SetRef(hud.AddComponent<EndCardView>(), "input", cat.GetComponent<PlayerInputReader>());
        }

        /// <summary>
        /// Puntos seguros para cargar una partida guardada con otro plano de Valdara: el último cuyo hito se
        /// haya alcanzado (§12.5). Con el plano actual se sigue usando el punto guardado.
        /// </summary>
        static void BuildSaveLayout(SaveSystem saves, Transform world, Transform cabin, Transform sector)
        {
            SetString(saves, "fileName", "valdara_guardado.json");
            SetString(saves, "layout", ValdaraLayout);
            Transform points = Group("Puntos seguros (otro plano)", world);
            (string flag, Vector3 position, float yaw)[] fallbacks =
            {
                ("", ValdaraSpawn, -20f),
                ("mora_entrada", new Vector3(1f, 0f, -37.4f), 180f),
                (Id("encuentro_corteza"), SenderoArenaRetry, 125f),
                (Id("puente_arroyo"), new Vector3(-3.2f, 0f, -24.6f), 0f),
                ("llegada_plaza", new Vector3(0f, 0f, -7f), 0f),
                ("brumo_conocido", cabin.TransformPoint(new Vector3(0f, 0f, -3.4f)), 0f),
                ("noche", sector.TransformPoint(new Vector3(0f, 0f, -4f)), 0f),
                ("amanecer", cabin.TransformPoint(new Vector3(0f, 0f, -3.4f)), 0f),
                ("brumo_mapa", new Vector3(0f, 0f, -7f), 0f),
                (Id("molino.puerta"), MillDoor + new Vector3(-6f, 0f, 3f), 90f),
            };
            Set(saves, "fallbacks", p =>
            {
                p.arraySize = fallbacks.Length;
                for (int i = 0; i < fallbacks.Length; i++)
                {
                    Transform point = Point(points, $"Punto seguro {i}", fallbacks[i].position, fallbacks[i].yaw);
                    SerializedProperty entry = p.GetArrayElementAtIndex(i);
                    entry.FindPropertyRelative("flag").stringValue = fallbacks[i].flag;
                    entry.FindPropertyRelative("point").objectReferenceValue = point;
                }
            });
        }

        /// <summary>
        /// Vista de revisión (desactivada): la aldea entera desde el sur, como la imagen de referencia.
        /// No es la cámara de juego; la captura «El Bosque/Capturar vista de revisión de Valdara».
        /// </summary>
        static void BuildReviewCamera(Transform world)
        {
            var go = new GameObject("Vista de revisión");
            go.transform.SetParent(world, false);
            Vector3 target = new Vector3(1f, 0f, 6f);
            const float elevation = 35f, distance = 108f;
            go.transform.position = target + Quaternion.Euler(elevation, 0f, 0f) * Vector3.back * distance;
            go.transform.LookAt(target);
            var review = go.AddComponent<Camera>();
            review.fieldOfView = 33f;
            review.nearClipPlane = 1f;
            review.farClipPlane = 420f;
            review.enabled = false;
        }

        // ---------- Utilidades ----------

        static void AddTalker(Transform character, string name, DialogueAsset dialogue, DialogueRunner runner)
        {
            if (character.GetComponent<Collider>() == null)
            {
                var capsule = character.gameObject.AddComponent<CapsuleCollider>();
                capsule.center = new Vector3(0f, 0.4f, 0f);
                capsule.height = 0.8f;
                capsule.radius = 0.18f;
            }
            Transform point = Group("Punto de interacción", character);
            point.localPosition = new Vector3(0f, 0.5f, 0f);
            var talker = character.gameObject.AddComponent<Talker>();
            SetString(talker, "displayName", name);
            SetRef(talker, "dialogue", dialogue);
            SetRef(talker, "runner", runner);
            SetRef(talker, "point", point);
        }

        /// <summary>Hace visible <paramref name="target"/> solo entre dos hitos. La puerta vive en un objeto siempre activo.</summary>
        static void Gate(Transform parent, GameObject target, string shownFrom = "", string hiddenFrom = "")
        {
            var gate = Group($"Fase: {target.name}", parent).gameObject.AddComponent<FlagGate>();
            SetRef(gate, "target", target);
            SetString(gate, "shownFrom", shownFrom);
            SetString(gate, "hiddenFrom", hiddenFrom);
        }

        /// <summary>Banda de <paramref name="width"/> m de <paramref name="a"/> a <paramref name="b"/>, con los extremos solapados.</summary>
        static GameObject Strip(string name, Transform parent, Vector3 a, Vector3 b, float width, Material material, float y, float height = 0.01f, bool collider = false)
        {
            Vector3 d = b - a;
            d.y = 0f;
            var rotation = Quaternion.LookRotation(d);
            Vector3 center = (a + b) / 2f;
            center.y = y;
            GameObject strip = collider
                ? Primitive(PrimitiveType.Cube, name, parent, center, new Vector3(width, height, d.magnitude + width), material, rotation)
                : Part(PrimitiveType.Cube, name, parent, center, new Vector3(width, height, d.magnitude + width), material, rotation);
            return strip;
        }

        /// <summary>Seto que cierra el paso: bloqueo recto de 0,7 m y matorrales del kit a lo largo, fuera de los cauces.</summary>
        static void Hedge(Transform parent, string name, Vector3 a, Vector3 b)
        {
            Solid(Strip(name, parent, a, b, 0.6f, null, 0.35f, 0.7f, collider: true));
            int count = Mathf.CeilToInt(Vector3.Distance(a, b) / 0.72f);
            for (int i = 0; i <= count; i++)
            {
                Vector3 p = Vector3.Lerp(a, b, (float)i / count) + new Vector3(Mathf.Sin(i * 2.4f) * 0.08f, 0f, 0f);
                if (ChannelClearance(p) < 0.25f) continue;
                Kit("Arbusto", parent, p, i * 77f, 1.05f + 0.15f * Mathf.Cos(i * 1.7f));
            }
        }

        /// <summary>
        /// Linde natural: un bloqueo continuo a lo largo de los puntos y, encima, matorrales de tamaños
        /// distintos que se salen de la línea, piedras y algún árbol por fuera. Semilla por linde.
        /// </summary>
        static void Thicket(Transform parent, string name, int seed, params Vector3[] points)
        {
            Transform thicket = Group(name, parent);
            var random = new System.Random(seed * 97);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            for (int i = 1; i < points.Length; i++)
            {
                Vector3 a = points[i - 1], b = points[i];
                Solid(Strip("Linde (bloqueo)", thicket, a, b, 0.8f, null, 0.45f, 0.9f, collider: true));
                Vector3 side = Vector3.Cross(Vector3.up, (b - a).normalized);
                float length = Vector3.Distance(a, b);
                for (float t = 0f; t < length; t += Range(0.6f, 1.1f))
                {
                    Vector3 p = Vector3.Lerp(a, b, t / length) + side * Range(-0.35f, 0.35f);
                    if (ChannelClearance(p) < 0.25f) continue;
                    float roll = Range(0f, 1f);
                    if (roll < 0.78f) Kit("Arbusto", thicket, p, Range(0f, 360f), Range(0.8f, 1.45f));
                    else if (roll < 0.92f) Kit(Range(0f, 1f) < 0.5f ? "Roca_A" : "Roca_B", thicket, p, Range(0f, 360f), Range(0.7f, 1.1f));
                    else Kit("Flores_Violetas", thicket, p + side * 0.5f, Range(0f, 360f), 1.2f, shadows: false);
                }
            }
        }

        /// <summary>Camino de tierra con un borde más oscuro debajo, como los de la referencia.</summary>
        static void PathChain(Transform parent, Material material, float width, params Vector3[] points)
        {
            Material border = Mat("Borde de camino", new Color(0.56f, 0.45f, 0.31f));
            for (int i = 1; i < points.Length; i++)
            {
                Strip("Borde", parent, points[i - 1], points[i], width + 0.36f, border, 0.0045f);
                Strip("Camino", parent, points[i - 1], points[i], width, material, 0.006f);
            }
        }

        /// <summary>
        /// Bloqueos invisibles a lo largo de una línea. Solo se alargan en las uniones interiores, así
        /// los extremos (el hueco del puente, la pasarela) quedan exactos.
        /// </summary>
        static void WallChain(string name, Transform parent, Vector3[] points, float thickness, float height)
        {
            for (int i = 1; i < points.Length; i++)
            {
                Vector3 a = points[i - 1], b = points[i];
                Vector3 d = (b - a).normalized;
                if (i > 1) a -= d * thickness / 2f;
                if (i < points.Length - 1) b += d * thickness / 2f;
                var go = new GameObject(name);
                go.transform.SetParent(parent, false);
                go.transform.localPosition = (a + b) / 2f + Vector3.up * height / 2f;
                go.transform.localRotation = Quaternion.LookRotation(b - a);
                go.AddComponent<BoxCollider>().size = new Vector3(thickness, height, Vector3.Distance(a, b));
            }
        }

        static void TreeLine(Transform parent, System.Random random, float spacing, params Vector3[] points)
        {
            for (int i = 1; i < points.Length; i++)
            {
                Vector3 d = points[i] - points[i - 1];
                Vector3 side = Vector3.Cross(Vector3.up, d.normalized);
                for (float t = 0f; t < d.magnitude; t += spacing)
                {
                    float jitter = (float)random.NextDouble() * 2f - 1f;
                    Vector3 p = points[i - 1] + d.normalized * (t + jitter) + side * jitter * 1.5f;
                    PlaceTree(parent, OnGround(p), 0.9f + (float)random.NextDouble() * 0.6f);
                }
            }
        }

        static void Lamppost(Transform parent, Vector3 position)
        {
            Transform lamp = Group("Farol", parent);
            lamp.localPosition = position;
            Solid(Primitive(PrimitiveType.Cylinder, "Poste", lamp, new Vector3(0f, 0.8f, 0f), new Vector3(0.08f, 0.8f, 0.08f), null));
            Kit("Farol", lamp, Vector3.zero, position.x * 90f);
            var light = new GameObject("Luz").AddComponent<Light>();
            light.transform.SetParent(lamp, false);
            light.transform.localPosition = new Vector3(0f, 1.7f, 0f);
            light.type = LightType.Point;
            light.color = new Color(1f, 0.74f, 0.45f);
            light.range = 6f;
            light.intensity = 1.6f;
        }
    }
}
