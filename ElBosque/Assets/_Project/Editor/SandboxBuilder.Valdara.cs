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
    /// Valdara en bloqueo (P07, §9.3–9.5): el recorrido S00–S09 del plano aprobado, con los mismos
    /// sistemas que el sandbox. La plaza está en el origen; la entrada al sur, tras el puente del
    /// arroyo; la cabaña de Brumo al oeste; la casa de Pip al este y el molino al norte, al otro
    /// lado del barranco: se llega por la pasarela (atajo) o por el camino del depósito (§9.6).
    /// El molino está en SandboxBuilder.Molino.cs. Se puede volver a ejecutar.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string ValdaraPath = Root + "/Scenes/Valdara.unity";

        static readonly Vector3 ValdaraSpawn = new Vector3(24f, 0f, -112f);
        static readonly Vector3 ClearingCenter = new Vector3(0f, 0f, -34f);
        static readonly Vector3 CabinCenter = new Vector3(-32f, 0f, 2f);
        static readonly Vector3 PipSectorCenter = new Vector3(44f, 0f, 0f);
        static readonly Vector3 Footbridge = new Vector3(-30f, 0f, 30f);
        static readonly Vector3 DepositCenter = new Vector3(30f, 0f, 31f);
        static readonly Vector3 MillDoor = new Vector3(0f, 0f, 54f);

        // El arroyo baja junto a la rueda del molino, rodea la aldea por el oeste y el sur y pasa bajo
        // el puente (x = 0). Es el límite de esos lados: se cruza solo por el puente.
        static readonly Vector3[] StreamWest =
        {
            new Vector3(-6f, 0f, 88f), new Vector3(-6.5f, 0f, 72f), new Vector3(-6.5f, 0f, 63f), new Vector3(-9f, 0f, 57f),
            new Vector3(-16f, 0f, 52f), new Vector3(-28f, 0f, 42f), new Vector3(-44f, 0f, 28f), new Vector3(-52f, 0f, 8f),
            new Vector3(-53f, 0f, -25f), new Vector3(-40f, 0f, -47f), new Vector3(-12f, 0f, -56f), new Vector3(-0.6f, 0f, -56f),
        };
        static readonly Vector3[] StreamEast =
        {
            new Vector3(0.6f, 0f, -56.06f), new Vector3(20f, 0f, -58f), new Vector3(50f, 0f, -62f), new Vector3(72f, 0f, -64f),
        };
        const float StreamWidth = 3f;

        [MenuItem("El Bosque/Construir Valdara")]
        public static void BuildValdara()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "valdara";

            BuildLighting();
            GameObject cat = BuildCat(ValdaraSpawn, -16f);
            Camera camera = BuildCamera(cat.transform);
            camera.farClipPlane = 160f;
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            DialogueRunner runner = BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);
            AnchorChoiceView choiceView = AddP05Interface(cat, director, "Sigue el camino de piedras hacia Valdara.");

            Transform world = new GameObject("Mundo").transform;
            BuildTerrain(world);
            BuildForest(world);
            BuildEntrance(world, runner);
            BuildArena(world, cat, director, ClearingCenter, "Claro de la entrada (Corteza)", 12f, dodgeWall: false);
            BuildPlaza(world, runner, cat.transform);
            Transform cabin = BuildCabin(world, runner);
            BuildChoiceSites(world, director, choiceView);

            Transform sector = Group("Sector de Pip", world);
            sector.SetLocalPositionAndRotation(PipSectorCenter, Quaternion.Euler(0f, 90f, 0f));
            NightSequence night = BuildNight(world, cabin, sector, cat, director);
            SetString(night, "dawnObjective", "Amanece. Enséñale a Brumo la cinta de Pip.");
            SetString(night.GetComponent<SaveSystem>(), "fileName", "valdara_guardado.json");
            BuildElio(world, runner);

            BuildMill(world, cat, director, runner);
            BuildRouteProgress(cat);

            EditorSceneManager.SaveScene(scene, ValdaraPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Valdara construida en {ValdaraPath}");
        }

        /// <summary>Valdara primero (la vista previa), después el sandbox. Cargar una partida necesita las dos.</summary>
        static void RegisterScenes()
        {
            var scenes = new System.Collections.Generic.List<EditorBuildSettingsScene>();
            foreach (string path in new[] { ValdaraPath, ScenePath })
                if (AssetDatabase.LoadAssetAtPath<SceneAsset>(path) != null) scenes.Add(new EditorBuildSettingsScene(path, true));
            EditorBuildSettings.scenes = scenes.ToArray();
        }

        // ---------- Terreno ----------

        static void BuildTerrain(Transform world)
        {
            Box("Suelo", world, new Vector3(4f, -0.1f, -18f), new Vector3(136f, 0.2f, 216f), Mat("Hierba", new Color(0.33f, 0.45f, 0.27f)));

            // Arroyo: el agua es continua; los bloqueos dejan libre el hueco del puente.
            Transform stream = Group("Arroyo", world);
            Material water = Mat("Agua", new Color(0.24f, 0.45f, 0.6f));
            var all = new System.Collections.Generic.List<Vector3>(StreamWest);
            all.AddRange(StreamEast);
            for (int i = 1; i < all.Count; i++)
                Strip("Agua", stream, all[i - 1], all[i], StreamWidth, water, 0.012f);
            WallChain("Orilla (bloqueo)", stream, StreamWest, StreamWidth, 1.2f);
            WallChain("Orilla (bloqueo)", stream, StreamEast, StreamWidth, 1.2f);

            // Barranco: separa la aldea del molino. Se cruza por la pasarela (x = −30) o se rodea por
            // su extremo este, por el camino del depósito.
            Transform gully = Group("Barranco", world);
            Material earth = Mat("Tierra oscura", new Color(0.25f, 0.2f, 0.15f));
            Strip("Fondo", gully, new Vector3(-45f, 0f, 30f), new Vector3(12f, 0f, 30f), 3f, earth, 0.008f);
            WallChain("Barranco (bloqueo)", gully, new[] { new Vector3(-45f, 0f, 30f), Footbridge + Vector3.left * 0.6f }, 3f, 1.2f);
            WallChain("Barranco (bloqueo)", gully, new[] { Footbridge + Vector3.right * 0.6f, new Vector3(12f, 0f, 30f) }, 3f, 1.2f);
            Material stone = Mat("Piedra", new Color(0.55f, 0.55f, 0.58f));
            Box("Peña del barranco", gully, new Vector3(13f, 0.7f, 30f), new Vector3(2.4f, 1.4f, 4f), stone, 12f);
            for (int i = 0; i < 9; i++)
            {
                float x = -40f + i * 6f + (i % 2) * 1.5f;
                if (Mathf.Abs(x - Footbridge.x) < 2.5f) continue;
                Box("Piedra del borde", gully, new Vector3(x, 0.15f, 28.2f - (i % 3) * 0.2f), new Vector3(0.7f, 0.3f, 0.5f), stone, i * 31f);
            }

            // Límites: lo que no cierran el arroyo y el barranco lo cierran filas de árboles (BuildForest).
            Transform bounds = Group("Límites (bloqueo)", world);
            WallChain("Límite de la entrada", bounds, new[] { new Vector3(-22f, 0f, -50f), new Vector3(-22f, 0f, -122f), new Vector3(42f, 0f, -122f), new Vector3(42f, 0f, -58f) }, 1f, 2f);
            WallChain("Límite este y norte", bounds, new[] { new Vector3(58f, 0f, -66f), new Vector3(58f, 0f, 16f), new Vector3(34f, 0f, 16f), new Vector3(34f, 0f, 82f), new Vector3(-9f, 0f, 82f) }, 1f, 2f);

            // Caminos: solo dibujados, sin colisión.
            Transform paths = Group("Caminos", world);
            Material dirt = Mat("Camino", new Color(0.55f, 0.46f, 0.33f));
            PathChain(paths, dirt, 3f, new Vector3(24f, 0f, -112f), new Vector3(20f, 0f, -98f), new Vector3(8f, 0f, -86f), new Vector3(-4f, 0f, -74f), new Vector3(0f, 0f, -62f), new Vector3(0f, 0f, -58f));
            PathChain(paths, dirt, 3f, new Vector3(0f, 0f, -54f), new Vector3(0f, 0f, -12f));
            PathChain(paths, dirt, 2.4f, new Vector3(-12f, 0f, 0f), new Vector3(-22f, 0f, 1f), new Vector3(-29.6f, 0f, 2f));
            PathChain(paths, dirt, 3f, new Vector3(12f, 0f, 0f), new Vector3(41.5f, 0f, 0f));
            PathChain(paths, dirt, 2.6f, new Vector3(8f, 0f, 9f), new Vector3(18f, 0f, 22f), new Vector3(23f, 0f, 31f), new Vector3(17f, 0f, 41f), new Vector3(7f, 0f, 46f));
            PathChain(paths, Mat("Sendero", new Color(0.5f, 0.44f, 0.3f)), 1.8f, new Vector3(-29.5f, 0f, 4.5f), new Vector3(-30.5f, 0f, 14f), new Vector3(-31f, 0f, 24f), Footbridge, new Vector3(-29f, 0f, 35f), new Vector3(-20f, 0f, 42f), new Vector3(-8f, 0f, 46f));

            // Faroles para orientarse de noche (§14.3).
            Transform lamps = Group("Faroles", world);
            foreach (Vector3 p in new[]
            {
                new Vector3(-9f, 0f, -9f), new Vector3(9f, 0f, -9f), new Vector3(9f, 0f, 9f), new Vector3(-9f, 0f, 9f),
                new Vector3(-20f, 0f, 2.8f), new Vector3(24f, 0f, -2f), new Vector3(34f, 0f, 2f),
                new Vector3(19f, 0f, 25f), new Vector3(14f, 0f, 44f), new Vector3(-6f, 0f, 43f), new Vector3(6f, 0f, 43f),
            })
                Lamppost(lamps, p);
        }

        static void BuildForest(Transform world)
        {
            // Referencias altas y bordes legibles (§9.5); sus copas se ocultan si tapan al gato.
            Transform forest = Group("Bosque", world);
            var random = new System.Random(7);
            // Fuera de los límites.
            TreeLine(forest, random, 6f, new Vector3(-13f, 0f, 88f), new Vector3(-14f, 0f, 66f), new Vector3(-22f, 0f, 57f), new Vector3(-32f, 0f, 48f), new Vector3(-50f, 0f, 34f), new Vector3(-59f, 0f, 8f), new Vector3(-60f, 0f, -25f), new Vector3(-47f, 0f, -52f));
            TreeLine(forest, random, 6f, new Vector3(-26f, 0f, -48f), new Vector3(-26f, 0f, -125f), new Vector3(46f, 0f, -125f), new Vector3(46f, 0f, -66f));
            TreeLine(forest, random, 6f, new Vector3(62f, 0f, -68f), new Vector3(62f, 0f, 19f), new Vector3(37.5f, 0f, 19f), new Vector3(37.5f, 0f, 85f), new Vector3(-6f, 0f, 86f));
            // Paso de la entrada: setos que llevan del puente al claro.
            Transform pass = Group("Paso de la entrada", world);
            Material hedge = Mat("Seto", new Color(0.22f, 0.36f, 0.2f));
            Strip("Seto oeste", pass, new Vector3(-6f, 0f, -57.5f), new Vector3(-6f, 0f, -26f), 0.6f, hedge, 0.35f, 0.7f, collider: true);
            Strip("Seto este", pass, new Vector3(6f, 0f, -58f), new Vector3(6f, 0f, -26f), 0.6f, hedge, 0.35f, 0.7f, collider: true);
            TreeLine(forest, random, 6f, new Vector3(-9f, 0f, -52f), new Vector3(-9f, 0f, -28f));
            TreeLine(forest, random, 6f, new Vector3(9f, 0f, -52f), new Vector3(9f, 0f, -28f));
            // Arboledas que dan forma a la curva ancha de la entrada.
            foreach (Vector3 p in new[]
            {
                new Vector3(34f, 0f, -92f), new Vector3(30f, 0f, -84f), new Vector3(36f, 0f, -76f), new Vector3(28f, 0f, -70f),
                new Vector3(-12f, 0f, -108f), new Vector3(-6f, 0f, -114f), new Vector3(-16f, 0f, -96f), new Vector3(2f, 0f, -110f),
                new Vector3(14f, 0f, -72f), new Vector3(18f, 0f, -66f),
                new Vector3(-18f, 0f, 14f), new Vector3(20f, 0f, -16f), new Vector3(-17f, 0f, -18f), new Vector3(22f, 0f, 12f),
                new Vector3(12f, 0f, 66f), new Vector3(20f, 0f, 72f), new Vector3(27f, 0f, 62f), new Vector3(8f, 0f, 76f),
                new Vector3(-40f, 0f, 12f), new Vector3(-38f, 0f, -12f), new Vector3(46f, 0f, -24f), new Vector3(30f, 0f, -40f),
            })
                PlaceTree(forest, p, 0.9f + (float)random.NextDouble() * 0.5f);
            // El árbol de las campanillas junto al puente: se ve desde el principio del camino.
            PlaceTree(forest, new Vector3(-14f, 0f, -70f), 2.2f);
        }

        // ---------- S00–S01: entrada, Mora y puente ----------

        static void BuildEntrance(Transform world, DialogueRunner runner)
        {
            Transform entrance = Group("Entrada", world);

            // Piedras blancas del sendero (C01.01).
            Material stone = Mat("PiedraBlanca", new Color(0.86f, 0.85f, 0.8f));
            Vector3[] road = { new Vector3(24f, 0f, -110f), new Vector3(20f, 0f, -98f), new Vector3(8f, 0f, -86f), new Vector3(-4f, 0f, -74f), new Vector3(0f, 0f, -62f) };
            int n = 0;
            for (int i = 1; i < road.Length; i++)
            {
                Vector3 d = road[i] - road[i - 1];
                for (float t = 0f; t < d.magnitude; t += 2.4f, n++)
                    Part(PrimitiveType.Cube, "Piedra", entrance, road[i - 1] + d.normalized * t + Vector3.up * 0.012f, new Vector3(0.7f, 0.02f, 0.5f), stone, Quaternion.Euler(0f, n * 17f, 0f));
            }

            Transform mora = Group("Mora (entrada)", entrance);
            BuildMora(mora, runner, new Vector3(8f, 0f, -86f), 135f, MoraEntranceDialogue(), "Mora");
            Gate(entrance, mora.gameObject, hiddenFrom: "llegada_plaza");

            Hint(entrance, "Ayuda: correr", TutorialHint.Action.Run, "Mantén para correr", new Vector3(24f, 0.6f, -108f), new Vector3(8f, 1.2f, 10f));
            Hint(entrance, "Ayuda: cuaderno", TutorialHint.Action.Notebook, "Cuaderno: objetivo y carta de Nara", new Vector3(-1f, 0.6f, -76f), new Vector3(8f, 1.2f, 8f));

            ItemDefinition plank = PlankItem();
            BuildPlankBridge(entrance, new Vector3(0f, 0f, -56f), 3.6f, StreamWidth, Id("puente_arroyo"), plank);
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            foreach (float x in new[] { -0.7f, 0.7f })
                Primitive(PrimitiveType.Cylinder, "Poste del puente", entrance, new Vector3(x, 0.7f, -58.2f), new Vector3(0.14f, 0.7f, 0.14f), wood);
            BuildPlankPickup(entrance, "Tabla 1", Id("tabla_1"), plank, new Vector3(-9f, 0.03f, -66f), 25f);
            BuildPlankPickup(entrance, "Tabla 2", Id("tabla_2"), plank, new Vector3(9f, 0.03f, -62f), -40f);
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
                Line("", "Valdara. Pasado el claro está la plaza; te espero allí."),
                Line("", "Si algo te sale al paso por el camino, no corras hacia ello. Míralo primero."),
            }));

        // ---------- S03–S04: plaza, Pip y Mora ----------

        static void BuildPlaza(Transform world, DialogueRunner runner, Transform player)
        {
            Transform plaza = Group("Plaza", world);
            Part(PrimitiveType.Cylinder, "Losas", plaza, new Vector3(0f, 0.007f, 0f), new Vector3(24f, 0.006f, 24f), Mat("Losas", new Color(0.62f, 0.6f, 0.55f)));

            // El soporte comunitario: dos raíces blancas señalan los dos lugares que se pueden proteger.
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            Primitive(PrimitiveType.Cylinder, "Soporte de la aldea", plaza, new Vector3(0f, 0.5f, 0f), new Vector3(0.7f, 0.5f, 0.7f), Mat("Piedra", new Color(0.55f, 0.55f, 0.58f)));
            Part(PrimitiveType.Sphere, "Piedra del ancla", plaza, new Vector3(0f, 1.15f, 0f), new Vector3(0.4f, 0.4f, 0.4f), white);
            Strip("Raíz hacia la pasarela", plaza, new Vector3(-0.4f, 0f, 0.4f), new Vector3(-9f, 0f, 9f), 0.12f, white, 0.03f);
            Strip("Raíz hacia el depósito", plaza, new Vector3(0.4f, 0f, 0.4f), new Vector3(8f, 0f, 9f), 0.12f, white, 0.03f);

            Transform arrival = Group("Llegada a la plaza", plaza);
            arrival.localPosition = new Vector3(0f, 1f, -9f);
            var arrivalVolume = arrival.gameObject.AddComponent<BoxCollider>();
            arrivalVolume.isTrigger = true;
            arrivalVolume.size = new Vector3(24f, 2f, 6f);
            var trigger = arrival.gameObject.AddComponent<FlagTrigger>();
            SetRef(trigger, "player", player);
            SetString(trigger, "flag", "llegada_plaza");

            Transform mora = Group("Mora (plaza)", plaza);
            BuildMora(mora, runner, new Vector3(-3.5f, 0f, -2.5f), 150f, MoraPlazaDialogue(), "Mora");
            Gate(plaza, mora.gameObject, shownFrom: "llegada_plaza", hiddenFrom: "molino_restaurado");

            // Pip lleva flores a la plaza por la tarde (C01.04, C02.02).
            Transform pip = BuildRabbit(plaza, "Pip (tarde)", new Vector3(4f, 0f, -3.5f), -140f,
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
                    Line("", "Vivo con mi padre, Elio, en la casa del farol, al este. Y Brumo tiene una cabaña para viajeros al oeste: dile que vas de mi parte."),
                })), runner);
            Gate(plaza, pip.gameObject, hiddenFrom: "noche");
        }

        static DialogueAsset MoraPlazaDialogue() => Dialogue("Mora_Plaza",
            Node("inicio", next: "menu", lines: new[]
            {
                Line("", "Esto es Valdara. La cabaña de Brumo está al oeste; el molino, al norte, al otro lado del barranco."),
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
                Line("", "Este soporte puede sostener uno de dos lugares esta noche: la pasarela del barranco o el depósito."),
                Line("", "La pasarela es el paso corto al molino. En el depósito guardo provisiones para las expediciones."),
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
            // La puerta da al este, hacia la plaza.
            Transform cabin = BuildHouse(world, "Cabaña de Brumo", CabinCenter, -90f);
            BuildHouseZone(cabin);
            BuildWitnessBox(cabin, Item("Cinta", "cinta", "cinta violeta", "cintas violetas"), "Elige qué proteger con el soporte de Mora: el atajo de la pasarela o el depósito.");
            BuildBed(cabin);

            Transform brumo = BuildBadger(world, "Brumo", new Vector3(-28.8f, 0f, 4.6f), 100f);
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
            hook.localPosition = new Vector3(-29.4f, 0f, -0.4f);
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

            // Atajo: la pasarela del barranco. Si no se protege, las raíces la cubren y bloquean.
            Transform variantRoot = Group("Pasarela (variantes)", area);
            Transform clear = Group("Pasarela", variantRoot);
            clear.localPosition = Footbridge;
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            Part(PrimitiveType.Cube, "Viga izq.", clear, new Vector3(-0.55f, 0.05f, 0f), new Vector3(0.08f, 0.08f, 3.8f), wood);
            Part(PrimitiveType.Cube, "Viga der.", clear, new Vector3(0.55f, 0.05f, 0f), new Vector3(0.08f, 0.08f, 3.8f), wood);
            for (int i = 0; i < 9; i++)
                Part(PrimitiveType.Cube, "Tablón", clear, new Vector3(0f, 0.07f, -1.6f + i * 0.4f), new Vector3(1.1f, 0.04f, 0.3f), wood);
            Transform roots = Group("Raíces sobre la pasarela", variantRoot);
            roots.localPosition = Footbridge;
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            for (int i = 0; i < 5; i++)
                Part(PrimitiveType.Capsule, "Raíz", roots, new Vector3(-0.5f + i * 0.25f, 0.15f, -0.3f + (i % 2) * 0.5f), new Vector3(0.14f, 0.9f, 0.14f), white, Quaternion.Euler(90f, 20f * (i - 2), 0f));
            Blocker("Raíces (bloqueo)", roots, new Vector3(0f, 0.6f, 0f), new Vector3(1.4f, 1.2f, 3f));
            roots.gameObject.SetActive(false);
            var footbridgeVariant = variantRoot.gameObject.AddComponent<SectorVariant>();
            SetRef(footbridgeVariant, "present", clear.gameObject);
            SetRef(footbridgeVariant, "affected", roots.gameObject);

            InspectionPoint fichaFootbridge = BuildFicha(area, director, "Ficha testigo de la pasarela", Footbridge + new Vector3(2.4f, 0f, -3f),
                Id("ficha_pasarela"), "ficha de la pasarela",
                "«Pasarela del barranco. La cruzan cada día Mora y los vecinos que suben al molino».",
                Evidence("FichaPasarela", "ficha_pasarela", "Ficha testigo de la pasarela",
                    "Placa grabada junto a la pasarela del barranco: el paso corto al molino que usan Mora y los vecinos cada día.",
                    Provenance.ProtectedAnchor),
                "Junto a la pasarela del barranco");
            BuildSite(area, view, support, fichaFootbridge, footbridgeVariant, Id("ancla_atajo"), "atajo de la pasarela", Footbridge + new Vector3(-2.4f, 0f, -3f),
                "conservas el paso corto al molino por la pasarela.",
                "al amanecer las raíces cubrirán la pasarela; habrá que rodear el barranco por el depósito.",
                "La pasarela resistió la noche: el paso corto al molino sigue abierto.",
                "Las raíces blancas cubren la pasarela. El camino del depósito sigue llevando al molino.");

            // Depósito: al este del barranco, junto al camino principal. Se abre hacia el oeste.
            Transform shed = Group("Depósito", area);
            shed.SetLocalPositionAndRotation(DepositCenter, Quaternion.Euler(0f, 90f, 0f));
            Transform front = Group("Fachada y tejado", shed);
            front.gameObject.AddComponent<IsoOccluder>();
            Box("Frente izq.", front, new Vector3(-1.5f, 0.8f, -1.5f), new Vector3(1f, 1.6f, 0.15f), wood);
            Box("Frente der.", front, new Vector3(1.5f, 0.8f, -1.5f), new Vector3(1f, 1.6f, 0.15f), wood);
            Box("Tejado", front, new Vector3(0f, 1.7f, 0f), new Vector3(4.4f, 0.2f, 3.4f), Mat("Tejado", new Color(0.42f, 0.2f, 0.18f)));
            Transform back = Group("Muros traseros", shed);
            back.gameObject.AddComponent<IsoOccluder>();
            Box("Pared trasera", back, new Vector3(0f, 0.8f, 1.5f), new Vector3(4f, 1.6f, 0.15f), wood);
            Box("Pared izq.", back, new Vector3(-2f, 0.8f, 0f), new Vector3(0.15f, 1.6f, 3f), wood);
            Box("Pared der.", back, new Vector3(2f, 0.8f, 0f), new Vector3(0.15f, 1.6f, 3f), wood);
            Transform contents = Group("Contenido", shed);
            contents.localPosition = new Vector3(0f, 0f, 0.4f);
            SectorVariant depositVariant = BuildDepositContents(contents, Id("lote_deposito"));

            InspectionPoint fichaDeposit = BuildFicha(area, director, "Ficha testigo del depósito", DepositCenter + new Vector3(-2.3f, 0f, 1.6f),
                Id("ficha_deposito"), "ficha del depósito",
                "«Depósito del camino del molino. Mora guarda aquí provisiones para las expediciones».",
                Evidence("FichaDepositoValdara", "ficha_deposito_valdara", "Ficha testigo del depósito",
                    "Placa grabada en el depósito del camino del molino: Mora guarda aquí las provisiones de las expediciones.",
                    Provenance.ProtectedAnchor),
                "Junto al depósito", 90f);
            BuildSite(area, view, support, fichaDeposit, depositVariant, Id("ancla_deposito"), "depósito", DepositCenter + new Vector3(-2.3f, 0f, -1.6f),
                "conservas un lote de provisiones (sirve también para un soporte auxiliar del molino).",
                "al amanecer el depósito perderá su lote adicional.",
                "El depósito resistió: el lote de provisiones te espera dentro.",
                "Las raíces han entrado en el depósito y el lote se ha perdido. El camino principal sigue igual.");
        }

        // ---------- Elio ----------

        static void BuildElio(Transform world, DialogueRunner runner)
        {
            // Elio aparece brevemente por la tarde, en la puerta de su casa (§9.2).
            Transform elio = BuildRabbit(world, "Elio (tarde)", PipSectorCenter + new Vector3(-2.4f, 0f, 1.4f), -100f, Mat("Elio pelaje", new Color(0.6f, 0.5f, 0.42f)), null);
            elio.localScale = Vector3.one * 1.2f;
            AddTalker(elio, "Elio", SimpleDialogue("Elio_Puerta",
                Line("", "Pip ha ido a la plaza con flores. Si lo ves, recuérdale que vuelva antes de que oscurezca.")), runner);
            Gate(world, elio.gameObject, hiddenFrom: "noche");
        }

        // ---------- Objetivos y cierre ----------

        static void BuildRouteProgress(GameObject cat)
        {
            GameObject systems = GameObject.Find("Sistemas");
            var route = systems.AddComponent<RouteProgress>();
            (string key, string label, string objective)[] steps =
            {
                ("mora_entrada", "S00 Mora en la entrada", "Busca dos tablas junto al arroyo y repara el puente."),
                (Id("puente_arroyo"), "S01 puente reparado", "Cruza el puente: Valdara está al norte."),
                (Id("encuentro_corteza"), "S02 Corteza desarmada", "Sigue hasta la plaza de Valdara."),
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
                ("brumo_mapa", "S07 mapa del molino", "Ve al molino, al norte. Por el camino, comprueba qué resistió."),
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

        static void PathChain(Transform parent, Material material, float width, params Vector3[] points)
        {
            for (int i = 1; i < points.Length; i++) Strip("Camino", parent, points[i - 1], points[i], width, material, 0.006f);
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
                    PlaceTree(parent, p, 0.9f + (float)random.NextDouble() * 0.6f);
                }
            }
        }

        static void PlaceTree(Transform parent, Vector3 position, float size)
        {
            Transform tree = Group("Árbol", parent);
            tree.localPosition = position;
            tree.gameObject.AddComponent<IsoOccluder>();
            Primitive(PrimitiveType.Cylinder, "Tronco", tree, new Vector3(0f, 1.25f * size, 0f), new Vector3(0.45f * size, 1.25f * size, 0.45f * size), Mat("Corteza árbol", new Color(0.35f, 0.25f, 0.18f)));
            Part(PrimitiveType.Sphere, "Copa", tree, new Vector3(0f, 3.4f * size, 0f), new Vector3(2.6f * size, 2.2f * size, 2.6f * size), Mat("Copa", new Color(0.25f, 0.42f, 0.3f)));
        }

        static void Lamppost(Transform parent, Vector3 position)
        {
            Transform lamp = Group("Farol", parent);
            lamp.localPosition = position;
            Primitive(PrimitiveType.Cylinder, "Poste", lamp, new Vector3(0f, 0.8f, 0f), new Vector3(0.08f, 0.8f, 0.08f), Mat("Hierro", new Color(0.3f, 0.3f, 0.33f)));
            Part(PrimitiveType.Cube, "Luz", lamp, new Vector3(0f, 1.65f, 0f), new Vector3(0.16f, 0.2f, 0.16f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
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
