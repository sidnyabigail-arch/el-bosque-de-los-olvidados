using System.Linq;
using ElBosque.Audio;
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
        const string ValdaraLayout = "valdara-v7-capitulo1";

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
            SenalesDeLaOrilla(world);
            MontarLetreros(world);
            DressAnchorSites(world.Find("Arraigo"));

            Transform sector = Group("Sector de Pip", world);
            sector.SetLocalPositionAndRotation(PipSectorCenter, Quaternion.identity);
            NightSequence night = BuildNight(world, cabin, sector, cat, director);
            SetString(night, "dawnObjective", ValdaraDawnObjective);
            Set(night, "requireNightBeforeRest", p => p.boolValue = true);
            BuildPipWing(sector.Find("Casa de Pip"));
            Light[] lamps = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Concat(
                world.Find("Faroles").GetComponentsInChildren<Light>(), sector.Find("Casa de Pip/Farol de Pip").GetComponentsInChildren<Light>()));
            SetRefs(night.GetComponent<TimeOfDay>(), "lamps", lamps);
            BuildElio(world, sector, runner);
            BuildNightCutscenes(world, runner, cat.transform, night);
            // C02.02: los cortos del farol y de la caja de testigos (SandboxBuilder.Cabana.cs), con Pip, Elio y Brumo ya puestos.
            BuildCabinCutscenes(world, runner, cat.transform);
            BuildCortoObjetoAusente(world, runner, cat.transform, sector);
            // C01.02: las tablas del puente A (SandboxBuilder.Puente.cs). Y cualquier conversación, en modo corto (Cortos.cs).
            BuildBridgeCutscene(world, runner, cat.transform);
            BuildDialogueStaging(world, runner, cat.transform);

            BuildMill(world, cat, director, runner);
            BuildVillage(world);
            BuildForestBackdrop(world, GroundArea);
            BuildWhiteHeart(world);
            BuildDecor(world);
            BuildGallinas(world);
            // Pájaros posados de la aldea (SandboxBuilder.Pajaros.cs; los del sendero los pone BuildSenderoLife).
            BuildVillageBirds(world);
            // Hojas de otoño que caen de los árboles (SandboxBuilder.Hojas.cs).
            BuildFallingLeaves(world);
            BuildValdaraAmbience(world);
            BuildRouteProgress(cat);
            ConfigureVillagePeople(world);
            PrepareJourneyReading(world);
            PrepararClaridadMundo(world);
            BuildSaveLayout(night.GetComponent<SaveSystem>(), world, cabin, sector);
            ConfigureValdaraFirstNightFlow(world, night);
            BuildReviewCamera(world);
            // Capa de decorado y pase de contorno vacío apagado: TER e INS no dibujan todo el bosque.
            Rendimiento.Apply(world);
            PrepararDetalleTER(world, director);

            PrepareFloodedVillage(world, true);
            MontaAmbienteRegional(scene, "Valdara");
            PrepareSwampJourney(world,true);
            BuildVillageDefence(world);
            PrepareArchiveJourney(world, true);
            EditorSceneManager.SaveScene(scene, ValdaraPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Valdara construida en {ValdaraPath}");
        }

        /// <summary>
        /// Sonido de la aldea (§14.4): zona de ambiente del arco de raíces hacia el norte, el río como un emisor a lo
        /// largo de todo su cauce y la rueda del molino, que solo suena a agua desde que se restaura el circuito (antes
        /// gira «por magia», sin agua). El bosque del sendero lo pone <see cref="BuildSenderoAmbience"/>.
        /// </summary>
        static void BuildValdaraAmbience(Transform world)
        {
            // Se puede volver a ejecutar sobre la escena ya construida (ApplyValdaraSound).
            Transform previous = world.Find("Sonido");
            if (previous != null) Object.DestroyImmediate(previous.gameObject);
            Transform sound = Group("Sonido", world);

            const float west = -58f, east = 46f, north = 64f;
            VillageAmbienceZone("Ambiente de la aldea", sound, new Vector3((west + east) / 2f, 10f, (EntranceArch.z + north) / 2f), 0f,
                new Vector3(east - west, 40f, north - EntranceArch.z));

            // La orilla norte al este del arco queda al sur de la z del arco: una segunda caja, girada, con su borde sur
            // dentro del cauce. Así la frontera con el bosque del sendero es el río y no una recta que corte la orilla.
            Vector3 bankFrom = new Vector3(2f, 0f, -30.5f), bankTo = new Vector3(42f, 0f, -46.6f), along = bankTo - bankFrom;
            float bankYaw = -Mathf.Atan2(along.z, along.x) * Mathf.Rad2Deg;
            const float bankDepth = 22f;
            Vector3 bankCenter = (bankFrom + bankTo) / 2f + Quaternion.Euler(0f, bankYaw, 0f) * Vector3.forward * (bankDepth / 2f) + Vector3.up * 10f;
            VillageAmbienceZone("Ambiente de la aldea (orilla este)", sound, bankCenter, bankYaw, new Vector3(along.magnitude, 40f, bankDepth));

            var riverLine = new Vector3[River.Length];
            for (int i = 0; i < River.Length; i++) riverLine[i] = River[i] + Vector3.up * (BaseHeight(River[i]) + WaterLevel);
            Group("Río (emisor)", sound).gameObject.AddComponent<AmbientEmitter>().Configure(SoundKeys.AmbRiver, 1f, 2f, 11f, riverLine);

            Transform wheel = Group("Rueda del molino (emisor)", sound);
            wheel.position = WheelCenter + Vector3.up * MillWheelLocal.y;
            wheel.gameObject.AddComponent<AmbientEmitter>().Configure(SoundKeys.AmbMillWheel, 1f, 2f, 13f, null, "molino_restaurado");
            BuildValdaraFootsteps(world, sound);
        }

        /// <summary>
        /// Lo que se pisa y no se deduce de la colisión: el suelo de Valdara es una sola malla de hierba, con las losas y
        /// el empedrado dibujados encima sin colisión. Zonas de piedra para la plaza y para cada tramo de calle empedrada
        /// (material «Camino» o «Losas»; «Sendero» es tierra), y el puente D, de piedra aunque su colisión sea un tablero.
        /// </summary>
        static void BuildValdaraFootsteps(Transform world, Transform sound)
        {
            Transform steps = Group("Superficies de los pasos", sound);
            Transform plaza = Group("Losas de la plaza", steps);
            plaza.position = Vector3.up * 0.5f;
            plaza.gameObject.AddComponent<FootstepSurface>().Configure(Surface.Piedra, true, new Vector3(1f, 3f, 1f), 1, 9.5f);
            foreach (MeshRenderer strip in world.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (strip.name != "Camino" || strip.sharedMaterial == null) continue;
                string material = strip.sharedMaterial.name;
                if (material != "Camino" && material != "Losas") continue;
                Transform zone = Group("Calle empedrada", steps);
                zone.SetPositionAndRotation(strip.transform.position + Vector3.up * 0.5f, strip.transform.rotation);
                Vector3 scale = strip.transform.lossyScale;
                zone.gameObject.AddComponent<FootstepSurface>().Configure(Surface.Piedra, true, new Vector3(scale.x, 3f, scale.z));
            }
            Transform stoneBridge = world.Find("Puentes/Puente de piedra (D)");
            if (stoneBridge != null && stoneBridge.GetComponent<FootstepSurface>() == null)
                stoneBridge.gameObject.AddComponent<FootstepSurface>().Configure(Surface.Piedra);
        }

        /// <summary>
        /// Rehace solo el grupo «Sonido» en la escena de Valdara abierta y la guarda. Reconstruir la región entera también
        /// reescribe materiales de otras regiones (Rendimiento.DisableEmptyOutlinePass); para ajustar el sonido basta esto.
        /// </summary>
        public static string ApplyValdaraSound()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath) return "La escena abierta no es Valdara: " + scene.path;
            GameObject root = GameObject.Find("Mundo");
            if (root == null) return "Falta «Mundo»";
            BuildValdaraAmbience(root.transform);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return "Sonido de Valdara rehecho: " + root.transform.Find("Sonido").GetComponentsInChildren<FootstepSurface>().Length + " zonas de pasos";
        }

        /// <summary>Caja de ambiente de la aldea. Prioridad 1: donde se solapa con el bosque del sendero, manda la aldea.</summary>
        static void VillageAmbienceZone(string name, Transform parent, Vector3 center, float yaw, Vector3 size)
        {
            Transform zone = Group(name, parent);
            zone.SetPositionAndRotation(center, Quaternion.Euler(0f, yaw, 0f));
            zone.gameObject.AddComponent<AmbienceZone>().Configure(SoundKeys.AmbVillage, SoundKeys.AmbForestNight, null, size, 0f, 1);
        }

        /// <summary>
        /// Rehace solo las gallinas en la escena de Valdara abierta y la guarda, con el pase de contorno apagado solo en sus
        /// materiales. Reconstruir la región entera también reescribe materiales de otras regiones.
        /// </summary>
        public static string ApplyValdaraGallinas()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath) return "La escena abierta no es Valdara: " + scene.path;
            GameObject root = GameObject.Find("Mundo");
            if (root == null) return "Falta «Mundo»";
            Transform previous = root.transform.Find("Gallinas");
            if (previous != null) Object.DestroyImmediate(previous.gameObject);
            DefineChannels();
            BuildGallinas(root.transform);
            Transform hens = root.transform.Find("Gallinas");
            if (hens == null) return "No se colocaron gallinas";
            var materials = new System.Collections.Generic.HashSet<Material>();
            foreach (MeshRenderer renderer in hens.GetComponentsInChildren<MeshRenderer>(true))
                foreach (Material material in renderer.sharedMaterials)
                    if (material != null) materials.Add(material);
            foreach (Material material in materials)
            {
                material.SetShaderPassEnabled("SRPDEFAULTUNLIT", material.HasProperty("_OutlineWidth") && material.GetFloat("_OutlineWidth") >= 0.01f);
                EditorUtility.SetDirty(material);
                AssetDatabase.SaveAssetIfDirty(material);
            }
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return "Gallinas colocadas: " + hens.GetComponentsInChildren<Gallina>(true).Length + ", " + materials.Count + " materiales";
        }

        /// <summary>Escenas jugables que Unity incluye en el build. Las regiones se regeneran desde sus builders.</summary>
        public static void RegisterScenes()
        {
            var scenes = new System.Collections.Generic.List<EditorBuildSettingsScene>();
            // La de inicio va primera: es la que arranca el juego compilado.
            foreach (string path in new[] { InicioPath, ValdaraPath, ScenePath, JardinPath, PantanoPath, SumergidaPath, SubScene, CorazonPath, CumbresEscena })
                if (AssetDatabase.LoadAssetAtPath<SceneAsset>(path) != null) scenes.Add(new EditorBuildSettingsScene(path, true));
            foreach (var previous in EditorBuildSettings.scenes)
                if (!scenes.Exists(known => known.path == previous.path)) scenes.Add(previous);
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

        // Las losas guía del suelo (rueda y libro con flecha) se retiraron el 2026-12-09: los letreros de
        // SandboxBuilder.Letreros.cs las sustituyen. Aquí solo queda el aspa «Paso cerrado» de la pasarela,
        // que es un estado del mundo y no una guía. Los dos puntos conservan donde estaban las antiguas losas.
        public static void ApplySenalesDeLaOrilla()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            SenalesDeLaOrilla(scene.GetRootGameObjects().Single(o => o.name == "Mundo").transform);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void SenalesDeLaOrilla(Transform world)
        {
            const string nombre = "Señales de los dos puentes";
            var caminos = world.Find("Caminos");
            var variantes = world.Find("Arraigo/Pasarela (variantes)");
            var libre = variantes.Find("Pasarela");
            var cerrada = variantes.Find("Raíces sobre la pasarela");
            Remove(caminos, nombre);   // retira también las losas y flechas de versiones anteriores
            Remove(libre, nombre);
            Remove(cerrada, nombre);
            var bloqueado = Group(nombre, cerrada);
            var raiz = ExistingMat("Raíz blanca", new Color(.92f,.92f,.88f), true);
            // Posición y rumbo de las dos antiguas losas con rueda: ahí cruza el camino el aspa cerrada.
            var cruces = new[]
            {
                (new Vector3(-14.62f,0,25.69f), new Vector3(-16.5f,0,29.5f)),
                (Footbridge + new Vector3(-.58f,0,-4.62f), Footbridge),
            };
            foreach (var (punto, siguiente) in cruces)
            {
                Vector3 rumbo = siguiente - punto;
                rumbo.y = 0;
                var losa = Matrix4x4.TRS(OnGround(punto), Quaternion.LookRotation(rumbo), Vector3.one);
                var aspa = Group("Paso cerrado", bloqueado);
                aspa.SetPositionAndRotation(losa.MultiplyPoint3x4(new Vector3(0,.18f,.38f)), Quaternion.LookRotation(rumbo));
                foreach (int lado in new[]{-1,1})
                    Part(PrimitiveType.Cube,"Raíz cruzada",aspa,Vector3.zero,new Vector3(.092f,.055f,.46f),raiz,
                         Quaternion.Euler(0,lado*47f,0));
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

        public static void ApplyRoturaDelPuenteDeLlegada()
        {
            foreach (var repair in Object.FindObjectsByType<RepairSpot>(FindObjectsInactive.Include))
                if (repair.PersistentId == "valdara.puente_arroyo")
                {
                    MostrarRoturaDelTablero(repair.transform);
                    return;
                }
            throw new System.InvalidOperationException("Falta el puente de la entrada de Valdara.");
        }

        static void MostrarRoturaDelTablero(Transform bridge)
        {
            var gap = bridge.Find("Hueco visible");
            Remove(gap, "Tablón caído");
            Remove(gap, "Restos sujetos a la viga");
            var splinters = Group("Restos sujetos a la viga", gap);
            var material = bridge.Find("Viga izq.").GetComponent<Renderer>().sharedMaterial;
            // Los extremos cuelgan del hueco. Las únicas tablas enteras están en la orilla y en el claro.
            Part(PrimitiveType.Cube, "Extremo astillado", splinters, new Vector3(-.45f, .045f, -.41f),
                 new Vector3(.29f, .032f, .14f), material, Quaternion.Euler(0, 3f, -9f));
            Part(PrimitiveType.Cube, "Fibra larga", splinters, new Vector3(-.28f, .015f, -.45f),
                 new Vector3(.21f, .023f, .045f), material, Quaternion.Euler(0, 8f, -18f));
            Part(PrimitiveType.Cube, "Fibra corta", splinters, new Vector3(-.31f, .027f, -.37f),
                 new Vector3(.14f, .024f, .035f), material, Quaternion.Euler(0, -12f, -9f));
        }

        [MenuItem("El Bosque/Valdara/Actualizar tutorial del sendero")]
        public static void ApplySenderoTutorial()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            Transform entrance = scene.GetRootGameObjects().Single(o => o.name == "Mundo").transform.Find("Entrada");
            ConfigurarTutorialDelSendero(entrance);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void ConfigurarTutorialDelSendero(Transform entrance)
        {
            foreach (string name in new[] { "Ayuda: moverse", "Ayuda: correr", "Ayuda: cuaderno", "Ayuda: hablar con Mora" })
                Remove(entrance, name);
            Hint(entrance, "Ayuda: moverse", TutorialHint.Action.Move, "Muévete y sigue el sendero",
                new Vector3(ValdaraSpawn.x, 1f, -142f), new Vector3(7f, 3f, 6f));
            Hint(entrance, "Ayuda: correr", TutorialHint.Action.Run, "Mantén mientras te mueves para correr",
                new Vector3(16f, 1f, -134f), new Vector3(14f, 3f, 9f));
            Hint(entrance, "Ayuda: cuaderno", TutorialHint.Action.Notebook, "Abre el cuaderno para ver tu objetivo",
                new Vector3(4f, 1f, -117f), new Vector3(10f, 3f, 9f));
            var mora = Hint(entrance, "Ayuda: hablar con Mora", TutorialHint.Action.Interact, "Acércate a Mora y habla con ella",
                new Vector3(-2f, 1f, -36f), new Vector3(6f, 3f, 6f));
            // La charla ya se explica en el prompt al apuntar a Mora. El aviso abreviado solo es de llegada.
            SetString(mora.GetComponent<TutorialHint>(), "hideAfterFlag", "mora_entrada");
        }

        static void BuildEntrance(Transform world, DialogueRunner runner)
        {
            Transform entrance = Group("Entrada", world);

            // Las piedras blancas, el bosque y los hitos del camino: BuildSendero.
            BuildSendero(world);

            BuildWelcome(entrance);

            Transform mora = Group("Mora (entrada)", entrance);
            BuildMora(mora, runner, new Vector3(-2.6f, 0f, -34.9f), 215f, MoraEntranceDialogue(), "Mora");
            Gate(entrance, mora.gameObject, hiddenFrom: "llegada_plaza");
            // C01.03: al volver junto a ella tras vencer a la Corteza, Mora habla del sello (SandboxBuilder.Capitulo1.cs).
            BuildMoraSeal(entrance, new Vector3(-2.6f, 0f, -34.9f), runner);

            ConfigurarTutorialDelSendero(entrance);

            // Puente A: el de la llegada, con dos tablones que faltan (C01.02). El río corre de este a oeste.
            ItemDefinition plank = PlankItem();
            BuildPlankBridge(entrance, BridgeA, 4.6f, RiverTop * 2f, Id("puente_arroyo"), plank);
            Transform bridge = entrance.Find("Puente");
            MostrarRoturaDelTablero(bridge);
            Kit("Puente_Llegada", bridge, Vector3.zero);
            Blocker("Tablero (colisión)", bridge, new Vector3(0f, 0.03f, 0f), new Vector3(1.24f, 0.1f, 5.2f));
            BridgeRails(bridge, 2.6f, 0.62f, alongZ: true);
            BuildPlankPickup(entrance, "Tabla 1", Id("tabla_1"), plank, PrimeraTablaDelCamino, 25f);
            DestacarPrimeraTabla(entrance);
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
        /// la cámara recorre la aldea (plaza y pozo, puesto de frutas, molino con su rueda, árbol de la biblioteca) con
        /// sus rótulos; acaba bajando al gato y fundiéndose con la isométrica, sin corte (VillageFlyover). Mientras vuela
        /// tiene cielo (FlightSkyMaterial).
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
        /// Recorrido de la bienvenida (puntos con su mirada, segundo y pausa), los segundos y los rótulos. Se puede volver
        /// a aplicar a la escena abierta, sin reconstruir Valdara, con SandboxBuilder.ApplyWelcomeRoute().
        /// </summary>
        static void ApplyWelcomeRoute(VillageFlyover flyover)
        {
            // Hitos, con las posiciones del constructor: el pozo en el origen, el puesto de frutas (BuildPlazaProps),
            // la rueda del molino (WheelCenter) y el árbol de la biblioteca (LibraryCenter), al otro lado del río.
            Vector3 stall = new Vector3(-8.3f, 0.9f, 3.6f);
            Vector3 wheel = WheelCenter + new Vector3(-1.3f, 2.2f, 1.1f);
            // El árbol entero, con su puerta (mira al suroeste): se le mira desde el sur-suroeste, a unos 27 m y a la
            // altura del primer tercio del tronco, con la copa entera dentro del cuadro.
            Vector3 library = LibraryCenter + new Vector3(0f, 9f, 0f);
            Vector3 libraryView = new Vector3(-45.6f, 10.6f, 14.6f);
            var route = new (Vector3 at, Vector3 look, float time, float flow, float fov)[]
            {
                // Detrás del arco, a la altura del gato: el claro y la plaza al fondo, enmarcados por las raíces.
                (new Vector3(-5f, 3.6f, -31f), new Vector3(-3.8f, 0f, -14f), 0f, 0.5f, 48f),
                // Sale por encima del arco.
                (new Vector3(-4.2f, 8.6f, -23f), new Vector3(-1f, 0.2f, -3.5f), 2.2f, 1f, 48f),
                // La plaza con el pozo.
                (new Vector3(1.4f, 11f, -11f), new Vector3(0f, 0.6f, 0.5f), 4.3f, 0.35f, 46f),
                // Parada breve ante el puesto de frutas, en el borde oeste de la plaza.
                (stall + new Vector3(3.9f, 2.9f, -4.4f), stall, 6.2f, 0f, 44f),
                (stall + new Vector3(3.4f, 2.75f, -3.95f), stall + new Vector3(0f, 0f, 0.1f), 7f, 0f, 44f),
                // Al norte entre la plaza y la casa comunal, por encima de los tejados.
                (new Vector3(-7.6f, 8.6f, 11.5f), new Vector3(-11f, 2.5f, 36f), 8.6f, 1f, 42f),
                // El molino y su rueda, desde la orilla sur del río.
                (new Vector3(-9.5f, 11f, 25.5f), wheel, 10f, 0f, 38f),
                (new Vector3(-9f, 10.7f, 26.5f), wheel + new Vector3(0.2f, 0f, 0f), 10.8f, 0f, 38f),
                // Se aparta hacia el oeste, por encima de los tejados, y se para ante el árbol de la biblioteca.
                (libraryView, library, 13.8f, 0f, 48f),
                (libraryView + new Vector3(0.25f, 0.1f, 0.8f), library + new Vector3(0f, 0.2f, 0f), 14.6f, 0f, 47f),
            };
            Set(flyover, "waypoints", prop =>
            {
                prop.arraySize = route.Length;
                for (int i = 0; i < route.Length; i++)
                {
                    SerializedProperty w = prop.GetArrayElementAtIndex(i);
                    w.FindPropertyRelative("position").vector3Value = route[i].at;
                    w.FindPropertyRelative("lookAt").vector3Value = route[i].look;
                    w.FindPropertyRelative("time").floatValue = route[i].time;
                    w.FindPropertyRelative("flow").floatValue = route[i].flow;
                    w.FindPropertyRelative("fieldOfView").floatValue = route[i].fov;
                }
            });
            // Después baja al gato (último encuadre: rumbo 35°, 38° hacia abajo, a 36 m) y se funde con la isométrica.
            SetFloat(flyover, "seconds", 19f);
            SetFloat(flyover, "settleSeconds", 2f);

            var captions = new (string text, float from, float to)[]
            {
                ("La plaza", 4.4f, 7.6f),
                ("El molino", 9f, 11.3f),
                ("La biblioteca", 12.9f, 15.5f),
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

        static readonly Vector3 PrimeraTablaDelCamino = new Vector3(-.1f, .06f, -37.65f);
        const string AvisoDeLasTablas = "Le faltan dos tablas. Una quedó junto a esa piedra blanca. La otra cayó en el claro del mojón.";
        const string ObjetivoDeLasTablas = "Busca una tabla junto a la piedra blanca del puente y la otra en el claro del mojón.";

        public static void ApplyIndicacionesDeLasTablas()
        {
            var escena = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            // El diálogo entero sale de MoraEntranceDialogue (las dos tablas señaladas y la frase de humor de C01.02).
            MoraEntranceDialogue();
            var entrada = escena.GetRootGameObjects().Single(obj => obj.name == "Mundo").transform.Find("Entrada");
            DestacarPrimeraTabla(entrada);
            AjustarEncuentroDelPuente(entrada.Find("Junto a Mora tras la Corteza").GetComponent<BoxCollider>(),
                                    entrada.InverseTransformPoint(entrada.Find("Mora (entrada)").GetComponentInChildren<Talker>(true).transform.position));
            var recorrido = Object.FindAnyObjectByType<RouteProgress>();
            Set(recorrido, "steps", lista =>
            {
                for (int i = 0; i < lista.arraySize; i++)
                {
                    var paso = lista.GetArrayElementAtIndex(i);
                    if (paso.FindPropertyRelative("key").stringValue == "mora_entrada")
                    {
                        paso.FindPropertyRelative("objective").stringValue = ObjetivoDeLasTablas;
                        return;
                    }
                }
                throw new System.InvalidOperationException("Falta el objetivo de las tablas.");
            });
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(escena);
        }

        static DialogueAsset MoraEntranceDialogue() => Dialogue("Mora_Entrada",
            Node("inicio", next: "menu", setFlag: "mora_entrada", lines: new[]
            {
                Line("", "Ayer juraría que este puente era más largo."),
                Line("Tú", "¿Y hoy?"),
                Line("", "Hoy prefiero cruzarlo antes de discutir con él."),
                MoraSenalaLaPrimeraTabla(),
                MoraSenalaElClaro(),
            }),
            Node("menu", choices: new[]
            {
                Choice("¿Conoces a Nara?", "nara"),
                Choice("¿Qué hay al otro lado?", "valdara"),
                Choice("Me encargo del puente.", ""),
            }),
            Node("nara", next: "menu", setFlag: "pista_lira", lines: new[]
            {
                Line("Tú", "Busco a Nara, mi abuela. ¿La conoces?"),
                // C01.02: «Ese signo es de campanera. Lira guarda libros de ese oficio, en el árbol de la aldea…».
                Line("", "Nara… No me suena. Pero ese signo de tu carta es de campanera. Lira guarda libros de ese oficio, en el árbol de la aldea."),
                Line("", "Primero necesitamos las dos tablas para cruzar."),
            }),
            Node("valdara", next: "menu", lines: new[]
            {
                Line("", "Valdara. Pasado el arco de raíces y el claro está la plaza; te espero allí.", "Senalar", EntranceArch),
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
            // Las dos raíces solo existen desde que Mora presenta el soporte y los dos lugares (C02.03, «mora_vinculo»):
            // antes se veían desde la llegada como dos líneas blancas que salían del pozo (también en la bienvenida).
            Transform roots = Group("Raíces del soporte", plaza);
            Strip("Raíz hacia la pasarela", roots, new Vector3(-0.4f, 0f, 0.4f), new Vector3(-5.6f, 0f, 7.6f), 0.12f, white, 0.03f);
            Strip("Raíz hacia el depósito", roots, new Vector3(0.4f, 0f, 0.4f), new Vector3(6.2f, 0f, 5.6f), 0.12f, white, 0.03f);
            Gate(plaza, roots.gameObject, shownFrom: "mora_vinculo");
            roots.gameObject.SetActive(false);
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

            // Pip por la tarde: cruza con su carrete al acabar la bienvenida, charla en la plaza y sujeta el farol en la
            // cabaña, donde regala la cinta (C01.04, C02.02; SandboxBuilder.Capitulo1.cs).
            BuildPipEvening(plaza, runner, player);
        }

        static DialogueAsset MoraPlazaDialogue() => Dialogue("Mora_Plaza",
            Node("inicio", next: "menu", lines: new[]
            {
                Line("", "Esto es Valdara. La cabaña de Brumo está al oeste; el molino, al norte, en la otra orilla del río.", "Senalar", Vector3.zero),
            }),
            Node("menu", choices: new[]
            {
                // C02.06: la escena de Mora ya no espera a la losa. La losa es una prueba opcional que se comenta después.
                Choice("¿Te acuerdas de Pip y de Elio?", "explanada", requiresFlag: "amanecer", hiddenAfter: "mora_explanada"),
                Choice("La losa del solar tiene tu marca.", "losa", requiresFlag: "valdara.marca_explanada", alsoRequiresFlag: "mora_explanada", hiddenAfter: "mora_losa"),
                Choice("Quiero proteger un lugar.", "arraigo", requiresFlag: "prueba_cinta_preservada", hiddenAfter: "ancla/activada"),
                Choice("¿Conoces a Nara?", "nara"),
                Choice("¿Resistió lo que protegí?", "atajo", requiresFlag: "ancla/eleccion/valdara.ancla_atajo", alsoRequiresFlag: "amanecer"),
                Choice("¿Resistió lo que protegí?", "deposito", requiresFlag: "ancla/eleccion/valdara.ancla_deposito", alsoRequiresFlag: "amanecer"),
                Choice("Nada más, gracias.", ""),
            }),
            // C02.03: el soporte portátil, su capacidad y el vínculo presente de Mora.
            Node("arraigo", next: "menu", setFlag: "mora_vinculo", lines: new[]
            {
                Line("", MoraPresentaSoporte, "Senalar", Vector3.zero),
                Line("", "Al norte, la pasarela de la izquierda acorta el viaje al molino. A la derecha, junto al puente de piedra, guardo cuerda y provisiones."),
                Line("", MoraFirmaFichas),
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
                Line("", "El depósito aguantó. Lleva sus provisiones y la cuerda con gancho. Con ella podrás apartar las raíces al volver del molino."),
            }),
            // C02.06. Mora solo conoce su plano. El gato le enseña la cinta antes de que ella sugiera consultar a Brumo.
            Node("explanada", setFlag: "mora_explanada", lines: new[]
            {
                Line("", "No recuerdo a nadie con esos nombres. ¿Dónde vivían?"),
                Line("Tú", "En la casa de las flores, al este. Ayer estaban aquí."),
                Line("", "Espera… En mi mapa hay una casa justo ahí. Y junto al tejado dibujé una rueda de agua.", "Senalar", PipSectorCenter),
                Line("", "No recuerdo la casa, pero esta marca la hice yo."),
                Line("Tú", "Mira, Pip me regaló esta cinta. ¿La reconoces?", "MostrarCinta"),
                Line("", "No, lo siento. ¿Se la has enseñado a Brumo? A lo mejor él se acuerda.", "Senalar", LanternHook),
            }),
            Node("losa", next: "menu", setFlag: "mora_losa", lines: new[]
            {
                Line("Tú", "La losa del solar tiene tu marca. Tejado, bifurcación y rueda."),
                Line("", "Entonces el suelo y mi mapa dicen lo mismo. A ninguno de los dos se le da bien inventar."),
            }));

        static DialogueAsset BrumoDialogue() => Dialogue("Brumo",
                Node("inicio", next: "menu", setFlag: "brumo_conocido", giveItem: Item("Farol", "farol", "farol", "faroles"), lines: new[]
                {
                    Line("", "Bienvenido. Soy Brumo, el carpintero. ¿Me ayudas con algo antes de que oscurezca?"),
                    Line("", "Toma este farol. Pip te ayudará a colgarlo en ese gancho del porche.", "Senalar", LanternHook),
                }),
                Node("menu", choices: new[]
                {
                    Choice("Brumo, ¿te acuerdas de Pip?", "pip", requiresFlag: "mora_explanada"),
                    // C02.01: lo que el gato vio en el este (corto C01.05) solo se puede contar si lo vio.
                    Choice("Vi un cobertizo deshacerse en el este.", "cobertizo", requiresFlag: "contradiccion_objeto_este", hiddenAfter: "brumo_cobertizo"),
                    Choice("¿Para qué sirve esta campanilla?", "campanilla", hiddenAfter: "brumo_campanilla"),
                    // C02.02: la caja guarda la prueba; el soporte es otra cosa. Antes y después de registrar la cinta se dice distinto.
                    Choice("¿Qué es esa caja?", "caja", requiresFlag: "valdara.pip_farol", hiddenAfter: "prueba_cinta_preservada"),
                    Choice("¿Qué quedó en la caja?", "caja_guardada", requiresFlag: "prueba_cinta_preservada", hiddenAfter: "amanecer"),
                    Choice("¿Puedo quedarme a dormir?", "dormir_sin_cinta", hiddenAfter: "prueba_cinta_preservada"),
                    Choice("¿Puedo quedarme a dormir?", "dormir", requiresFlag: "prueba_cinta_preservada", hiddenAfter: "ancla/activada"),
                    Choice("El ancla está lista. ¿Puedo descansar?", "descanso", requiresFlag: "ancla/activada", hiddenAfter: NightSequence.WakeFlag),
                    Choice("¿Recuerdas a Pip?", "marca_de_mora", requiresFlag: "amanecer", hiddenAfter: "mora_explanada"),
                    Choice("Hasta luego.", ""),
                }),
                Node("descanso", next: "menu", lines: new[] { Line("", "Claro. Ya has hecho tu parte. Que descanses.") }),
                // Orden: cinta → caja → fragmento → soporte. La caja guarda la prueba; el soporte es donde se elige el ancla.
                Node("dormir_sin_cinta", next: "menu", lines: new[] { Line("", BrumoOfreceLaCama) }),
                Node("dormir", next: "menu", lines: new[]
                {
                    Line("", BrumoPresentaSoporte),
                    Line("", BrumoInvitaAElegir),
                }),
                Node("caja", next: "menu", lines: new[]
                {
                    Line("", "Es mi caja de testigos. La uso para guardar las cosas que me traen los viajeros."),
                    Line("", "Prueba con la cinta que te regaló Pip. Ponla sobre la hoja y toca la campanilla."),
                }),
                Node("caja_guardada", next: "menu", lines: new[]
                {
                    Line("", "¿Viste las dos puntadas que quedaron en la hoja? Son las de la cinta de Pip."),
                    Line("", "Te dejé la caja en la cabaña, junto a la cama."),
                }),
                // C02.01 del guion: la campanilla de campanera y su función, limitada.
                Node("campanilla", next: "menu", setFlag: "brumo_campanilla", lines: new[]
                {
                    Line("", "Es de las que usaban las campaneras. Al anochecer las hacían sonar junto a los soportes."),
                    Line("", "Así protegían un lugar durante la noche. Al amanecer seguía tal como lo habían dejado."),
                    Line("", "Nara subía a hacerlo cada tarde."),
                    Line("Tú", "Nara es mi abuela."),
                    Line("", "¿Tu abuela? Hace tiempo que no la vemos bajar."),
                }),
                // C02.01 del guion, tras el corto C01.05: Brumo no recuerda el cobertizo y explica el alcance del soporte.
                Node("cobertizo", next: "menu", setFlag: "brumo_cobertizo", lines: new[]
                {
                    Line("Tú", "Vi un cobertizo deshacerse entre raíces blancas. Solo quedó la hierba."),
                    Line("", "No recuerdo ningún cobertizo. El soporte de bronce junto al pozo de la plaza solo puede sostener un ramal."),
                    Line("", "El ramal que proteges con la campanilla sigue en su sitio al amanecer."),
                }),
                Node("marca_de_mora", lines: new[] {
                    Line("", "¿Pip? No, ese nombre no me suena."),
                    Line("", "En el solar del este hay una losa con una marca. Fíjate bien en el dibujo y cuéntaselo a Mora. Ella hizo el mapa del pueblo."),
                }),
                Node("pip", setFlag: "brumo_mapa", lines: new[]
                {
                    Line("", "¿Pip? No, no me acuerdo de él."),
                    Line("Tú", "Me regaló esta cinta. Anoche la pusimos juntos en tu caja.", "MostrarCinta"),
                    Line("", "Una puntada larga y otra corta… Sí, mira. Aquí en la hoja quedaron las dos."),
                    Line("Tú", "Mora dibujó una rueda de agua junto a su casa. ¿Sabes por qué?"),
                    Line("", "Es la rueda del molino. De allí salen las raíces que llegan a las casas del este."),
                    Line("", "La que pasa por el pozo se cortó un poco más allá. Si pones la rueda en marcha, verás dónde se interrumpe."),
                    Line("", "El molino está al norte. Cruza el río y sigue las placas del camino."),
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
            BuildWitnessBox(cabin, Item("Cinta", "cinta", "cinta violeta", "cintas violetas"), "Lleva el fragmento del mojón a uno de los dos soportes: el atajo de la pasarela o el depósito.");
            BuildBed(cabin);

            Transform brumo = BuildBadger(world, "Brumo", new Vector3(-26.3f, 0f, 2.2f), 110f);
            AddTalker(brumo, "Brumo", BrumoDialogue(), runner);
            PrepararCamaraDelPorche(world);
            // Martillea en su banco mientras no habla; al acabar la conversación vuelve a mirarlo.
            NpcAnimator brumoAnimation = AnimateNpc(brumo, "Brumo", runner, idleClip: "Martillar");
            if (brumoAnimation != null) Set(brumoAnimation, "returnToStartYaw", p => p.boolValue = true);

            // Colocar el farol (C02.01): un gancho junto a la puerta.
            Transform hook = Group("Gancho del farol", world);
            hook.localPosition = LanternHook;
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
            // Se cuelga con Pip sujetándolo, y entonces regala la cinta (C02.02, SandboxBuilder.Capitulo1.cs).
            BuildLanternHook(hook, empty.gameObject, lit.gameObject, runner);
            return cabin;
        }

        public static void ApplyCamaraDelPorche()
        {
            var escena = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición para preparar el porche.");
            if (PrepararCamaraDelPorche(System.Array.Find(escena.GetRootGameObjects(), o => o.name == "Mundo").transform))
                EditorSceneManager.MarkSceneDirty(escena);
        }

        static bool PrepararCamaraDelPorche(Transform mundo)
        {
            Transform cabana = mundo.Find("Cabaña de Brumo");
            var brumo = mundo.Find("Brumo");
            var escenario = brumo.GetComponent<DialogueStage>();
            if (!escenario) escenario = brumo.gameObject.AddComponent<DialogueStage>();
            var datos = new SerializedObject(escenario);
            bool cambio = false;
            void Puesto(string nombre, string campo, Vector3 lugar)
            {
                var marca = cabana.Find(nombre);
                if (!marca) { marca = Group(nombre, cabana); cambio = true; }
                if ((marca.position - lugar).sqrMagnitude > .000001f) { marca.position = lugar; cambio = true; }
                var referencia = datos.FindProperty(campo);
                if (referencia.objectReferenceValue != marca) { referencia.objectReferenceValue = marca; cambio = true; }
            }
            Puesto("Cámara desde el camino del pozo", "puestoDerecho", new Vector3(-24.05f, 1.5f, .70f));
            Puesto("Cámara desde el camino de la leñera", "puestoIzquierdo", new Vector3(-28.15f, 1.5f, .58f));
            if (cambio) datos.ApplyModifiedPropertiesWithoutUndo();
            return cambio;
        }

        /// <summary>Gancho del farol, junto a la puerta de la cabaña; Brumo lo señala.</summary>
        static Vector3 LanternHook => CabinCenter + new Vector3(2.05f, 0f, -2.6f);

        static Transform BuildBadger(Transform parent, string name, Vector3 position, float yaw)
        {
            // Tejón robusto (§3: Brumo), un poco más alto que el gato: el modelo de Blender (Art/Personajes/brumo,
            // SandboxBuilder.Personajes.cs) con el mazo en la mano y su banco de trabajo delante.
            Transform badger = Group(name, parent);
            badger.localPosition = position;
            badger.localRotation = Quaternion.Euler(0f, yaw, 0f);
            NpcModel(badger, "Brumo");
            BrumoBench(parent, position, yaw);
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
                "conservas provisiones para el molino y una cuerda con gancho para despejar la pasarela al volver.",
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
            Vector3 at = sector.TransformPoint(new Vector3(-1.7f, 0f, -2.6f));
            bool modeled = NpcImport.HasModel("Elio");
            Transform elio;
            if (modeled)
            {
                // El modelo de Blender (Art/Personajes/fbx/Elio.fbx, con Elio_Ramo en la mano), en Reposo. La cápsula, la de
                // la figura de primitivas a 1,2.
                elio = Group("Elio (tarde)", world);
                elio.SetLocalPositionAndRotation(at, Quaternion.Euler(0f, 200f, 0f));
                NpcModel(elio, "Elio");
                var capsule = elio.gameObject.AddComponent<CapsuleCollider>();
                capsule.center = new Vector3(0f, 0.48f, 0f);
                capsule.height = 0.96f;
                capsule.radius = 0.216f;
            }
            else
            {
                elio = BuildRabbit(world, "Elio (tarde)", at, 200f, Mat("Elio pelaje", new Color(0.6f, 0.5f, 0.42f)), null);
                elio.localScale = Vector3.one * 1.2f;
            }
            AddTalker(elio, "Elio", SimpleDialogue("Elio_Puerta",
                Line("", "Pip ha ido a la plaza con flores. Si lo ves, recuérdale que vuelva antes de que oscurezca.")), runner);
            if (modeled) AnimateNpc(elio, "Elio", runner);
            Gate(world, elio.gameObject, hiddenFrom: "pip_desplazado");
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
                ("mora_entrada", "S00 Mora en la entrada", ObjetivoDeLasTablas),
                (Id("encuentro_corteza"), "S02 Corteza desarmada", "Recoge el fragmento que dejó la Corteza y lleva las dos tablas al puente."),
                (Id("puente_arroyo"), "S01 puente reparado", "Cruza el puente y el arco de raíces: Valdara está al norte."),
                // Los hitos que pueden llegar en cualquier orden (Pip, el camino de fuera) no cambian el objetivo: solo
                // anotan su minuto. Así un hito tardío no devuelve el cuaderno a un objetivo ya cumplido.
                (LostRoadFlag, "C01.01 camino de fuera perdido", ""),
                ("bienvenida_valdara", "C01.04 bienvenida", ""),
                ("pip_conocido", "C01.04 Pip conocido", ""),
                ("llegada_plaza", "S03 llegada a la plaza", "Busca la cabaña de Brumo, al oeste de la plaza."),
                ("brumo_conocido", "S03 Brumo", "Espera a Pip en el porche y colgad el farol en el gancho junto a la puerta."),
                (Id("gancho_farol"), "S03 farol colgado", ""),
                (Id("pip_farol"), "S03 cinta de Pip", "Pon la cinta de Pip en la caja del porche y toca la campanilla."),
                ("prueba_cinta_preservada", "S03 cinta registrada", ""),
                ("mora_vinculo", "S04 soporte de Mora", GuiaSoporte),
                ("ancla/activada", "S04 lugar protegido", ""),
                (NightSequence.WakeFlag, "S05 despertar", ""),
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
                // Tras la bienvenida: donde queda el gato al acabar, en el camino del arco a la plaza.
                ("bienvenida_valdara", OnGround(new Vector3(-2f, 0f, -15f)), 8f),
                ("llegada_plaza", new Vector3(0f, 0f, -7f), 0f),
                ("brumo_conocido", cabin.TransformPoint(new Vector3(0f, 0f, -3.4f)), 0f),
                (NightSequence.DoorFlag, sector.TransformPoint(new Vector3(0f, 0f, -4f)), 0f),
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
