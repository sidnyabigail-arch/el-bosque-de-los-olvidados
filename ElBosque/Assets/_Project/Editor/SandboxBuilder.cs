using ElBosque.Cameras;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Construye con primitivas la escena de prueba única de P01–P03 (§13.1, §15.3): suelo,
    /// recorrido con esquinas, casa con puerta, mesa, lámpara y diario, un borde contextual,
    /// el boceto del gato y el área de interacciones de P02 (SandboxBuilder.P02.cs).
    /// Se puede volver a ejecutar: regenera la escena desde cero.
    /// Escala de referencia: gato de 0,85 m hasta la cabeza (§10.3).
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string Root = "Assets/_Project";
        const string ScenePath = Root + "/Scenes/Sandbox.unity";
        const string MaterialFolder = Root + "/Materials/Greybox";
        const string ControlsPath = Root + "/Input/ElBosqueControls.inputactions";
        const string CatModelPath = Root + "/Art/Models/Gato.fbx";

        static readonly Vector3 SpawnPoint = new Vector3(0f, 0f, -8f);
        // Mesas a la escala del gato (ojos a 0,60 m): lo que hay encima queda por debajo de la mirada.
        const float DeskHeight = 0.32f;
        const float LecternTilt = 30f;

        [MenuItem("El Bosque/Construir sandbox")]
        public static void Build()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids = "sandbox";
            channels.Clear();
            placedTrees.Clear();
            PixelArt.SetupRenderer();

            BuildLighting();
            GameObject cat = BuildCat(SpawnPoint, 0f);
            Camera camera = BuildCamera(cat.transform);
            Interactor interactor = WireCat(cat, camera.transform);
            CameraDirector director = BuildDirector(camera, cat);
            AddCatCombat(cat, director);
            AddResonance(cat, director);
            AddCatAnimation(cat);
            DialogueRunner runner = BuildSystems(cat.GetComponent<PlayerInputReader>(), interactor, director, camera);

            Transform world = new GameObject("Mundo").transform;
            BuildGround(world);
            BuildCornerPath(world);
            Transform house = BuildHouse(world, "Casa de prueba", new Vector3(-6f, 0f, 2f), 0f);
            BuildMora(world, runner, new Vector3(-4.9f, 0f, -0.35f), -135f, MoraDialogue());
            PrepararNaraSandbox(world, runner);
            BuildLedge(world);
            BuildTrees(world);
            BuildP02Area(world);
            BuildP03(world, house, director);
            BuildArena(world, cat, director, ArenaCenter);
            BuildP05(world, house, cat, director);
            BuildP06(world, house, cat, director);
            ConstruirEnsayoConservador(world, cat, director);

            EditorSceneManager.SaveScene(scene, ScenePath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Sandbox construido en {ScenePath}");
        }

        // ---------- Mundo ----------

        static void BuildLighting()
        {
            var sun = new GameObject("Sol (tarde)").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1f, 0.84f, 0.66f);
            sun.intensity = 1.3f;
            sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(42f, -35f, 0f);

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.42f, 0.54f, 0.68f);
            RenderSettings.ambientEquatorColor = new Color(0.56f, 0.47f, 0.42f);
            RenderSettings.ambientGroundColor = new Color(0.24f, 0.22f, 0.2f);
        }

        static void BuildGround(Transform world)
        {
            Box("Suelo", world, new Vector3(0f, -0.1f, 0f), new Vector3(60f, 0.2f, 60f), Mat("Hierba", new Color(0.42f, 0.51f, 0.24f)));

            // Piedras blancas del sendero (C01.01): solo visuales, sin colisión.
            Material stone = Mat("PiedraBlanca", new Color(0.86f, 0.85f, 0.8f));
            Transform path = new GameObject("Sendero de piedras").transform;
            path.SetParent(world, false);
            for (int i = 0; i < 9; i++)
            {
                float z = -10f + i * 1.2f;
                float x = Mathf.Sin(i * 0.7f) * 0.5f;
                GameObject flagstone = Box($"Piedra {i}", path, new Vector3(x, 0.01f, z), new Vector3(0.7f, 0.02f, 0.5f), stone, i * 17f);
                Object.DestroyImmediate(flagstone.GetComponent<Collider>());
            }
        }

        static void BuildCornerPath(Transform world)
        {
            // Pasillo en L de 2,4 m de ancho con setos bajos (0,6 m) para que no tapen al gato en ISO.
            Material hedge = Mat("Seto", new Color(0.22f, 0.36f, 0.2f));
            Transform corridor = new GameObject("Recorrido con esquinas").transform;
            corridor.SetParent(world, false);
            const float h = 0.6f, t = 0.25f;
            Box("Seto sur", corridor, new Vector3(5.6f, h / 2, -3.2f), new Vector3(7.2f + t, h, t), hedge);
            Box("Seto norte", corridor, new Vector3(4.4f, h / 2, -0.8f), new Vector3(4.8f, h, t), hedge);
            Box("Seto este", corridor, new Vector3(9.2f, h / 2, 1.4f), new Vector3(t, h, 9.2f), hedge);
            Box("Seto oeste", corridor, new Vector3(6.8f, h / 2, 2.6f), new Vector3(t, h, 6.8f), hedge);
        }

        /// <summary>Casa de 4,5 × 3,5 m con la puerta en su lado −Z local; <paramref name="yaw"/> la orienta.</summary>
        static Transform BuildHouse(Transform world, string name, Vector3 position, float yaw)
        {
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            Material floorMat = Mat("Suelo madera", new Color(0.62f, 0.47f, 0.3f));
            Material doorMat = Mat("Puerta", new Color(0.36f, 0.22f, 0.13f));

            Transform house = new GameObject(name).transform;
            house.SetParent(world, false);
            house.localPosition = position;
            house.localRotation = Quaternion.Euler(0f, yaw, 0f);

            // Huella 4,5 × 3,5 m, muros de 2,2 m; puerta de 0,8 × 1,25 m a escala del gato (§14.1).
            const float w = 4.5f, d = 3.5f, h = 2.2f, t = 0.2f, doorW = 0.8f, doorH = 1.25f;
            Box("Suelo interior", house, new Vector3(0f, 0.02f, 0f), new Vector3(w, 0.04f, d), floorMat);

            // Fachada y tejado se ocultan juntos; los muros traseros forman otro grupo (§11.9). El dibujo
            // es la casa de entramado del kit; las cajas quedan como colisión.
            Transform front = Group("Fachada y tejado", house);
            front.gameObject.AddComponent<IsoOccluder>();
            float side = (w - doorW) / 2f;
            Solid(Box("Muro sur izq.", front, new Vector3(-(doorW + side) / 2f, h / 2, -d / 2), new Vector3(side, h, t), null));
            Solid(Box("Muro sur der.", front, new Vector3((doorW + side) / 2f, h / 2, -d / 2), new Vector3(side, h, t), null));
            Solid(Box("Dintel", front, new Vector3(0f, (h + doorH) / 2f, -d / 2), new Vector3(doorW, h - doorH, t), null));
            Solid(Box("Muro oeste", front, new Vector3(-w / 2, h / 2, 0f), new Vector3(t, h, d), null));
            Solid(Box("Tejado", front, new Vector3(0f, h + 0.1f, 0f), new Vector3(w + 0.4f, 0.2f, d + 0.4f), null));
            GableColliders(front, new Vector3(0f, h + 1.55f, 0f), w + t, (d + t) / 2f, 1.55f, alongX: true);
            Kit("Casa_Fachada", front, Vector3.zero);

            Transform back = Group("Muros traseros", house);
            back.gameObject.AddComponent<IsoOccluder>();
            Solid(Box("Muro norte", back, new Vector3(0f, h / 2, d / 2), new Vector3(w, h, t), null));
            Solid(Box("Muro este", back, new Vector3(w / 2, h / 2, 0f), new Vector3(t, h, d), null));
            Kit("Casa_Trasera", back, Vector3.zero);

            // Puerta interactiva (P02). El punto de interacción es el centro del vano, que no gira;
            // la hoja abre hacia dentro.
            Transform doorRoot = Group("Puerta", house);
            doorRoot.localPosition = new Vector3(0f, 0f, -d / 2);
            Transform doorway = Group("Centro del vano", doorRoot);
            doorway.localPosition = new Vector3(0f, 0.6f, 0f);
            Transform hinge = Group("Bisagra", doorRoot);
            hinge.localPosition = new Vector3(doorW / 2, 0f, 0f);
            Box("Hoja de puerta", hinge, new Vector3(-doorW / 2, doorH / 2, 0f), new Vector3(doorW - 0.02f, doorH - 0.02f, 0.06f), doorMat);
            var door = doorRoot.gameObject.AddComponent<Door>();
            SetRef(door, "hinge", hinge);
            SetRef(door, "point", doorway);
            SetString(door, "persistentId", Id("casa.puerta"));

            // Mesa, lámpara y diario: el trío de §14.2 para probar las tres distancias.
            Transform table = Group("Mesa", house);
            table.localPosition = new Vector3(0.9f, 0f, 0.6f);
            Box("Tablero", table, new Vector3(0f, DeskHeight - 0.025f, 0f), new Vector3(0.9f, 0.05f, 0.6f), wood);
            foreach (Vector2 leg in new[] { new Vector2(-0.4f, -0.25f), new Vector2(0.4f, -0.25f), new Vector2(-0.4f, 0.25f), new Vector2(0.4f, 0.25f) })
                Box("Pata", table, new Vector3(leg.x, (DeskHeight - 0.05f) / 2f, leg.y), new Vector3(0.05f, DeskHeight - 0.05f, 0.05f), wood);
            Lectern(table, wood, "Diario", new Vector3(-0.15f, DeskHeight, 0f), new Vector3(0.18f, 0.03f, 0.13f), 12f);

            GameObject lamp = Primitive(PrimitiveType.Cylinder, "Lámpara", table, new Vector3(0.25f, DeskHeight + 0.08f, 0.1f), new Vector3(0.09f, 0.08f, 0.09f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
            Object.DestroyImmediate(lamp.GetComponent<Collider>());
            var glow = new GameObject("Luz lámpara").AddComponent<Light>();
            glow.transform.SetParent(lamp.transform, false);
            glow.transform.localPosition = new Vector3(0f, 1.5f, 0f);
            glow.type = LightType.Point;
            glow.color = new Color(1f, 0.75f, 0.45f);
            glow.range = 3.5f;
            glow.intensity = 2.5f;
            glow.shadows = LightShadows.Soft;
            return house;
        }

        static void BuildLedge(Transform world)
        {
            // Plataforma de 0,5 m: más alta que el stepOffset (0,12 m), así que solo se sube con el paso contextual.
            Transform ledge = new GameObject("Borde contextual").transform;
            ledge.SetParent(world, false);
            ledge.localPosition = new Vector3(0f, 0f, 7f);
            Box("Plataforma", ledge, new Vector3(0f, 0.25f, 0f), new Vector3(3f, 0.5f, 2.5f), Mat("Piedra", new Color(0.55f, 0.55f, 0.58f)));

            GameObject mark = Box("Marca del borde", ledge, new Vector3(0f, 0.505f, -1.18f), new Vector3(1.6f, 0.02f, 0.12f), Mat("Marca borde", new Color(0.95f, 0.78f, 0.25f), emissive: true));
            Object.DestroyImmediate(mark.GetComponent<Collider>());

            Transform edge = Group("Arista", ledge);
            edge.localPosition = new Vector3(0f, 0.5f, -1.25f);
            edge.localRotation = Quaternion.LookRotation(Vector3.back);
            Transform landing = Group("Llegada", ledge);
            landing.localPosition = new Vector3(0f, 0.5f, -0.7f);

            var step = ledge.gameObject.AddComponent<ContextualStep>();
            SetRef(step, "edge", edge);
            SetRef(step, "landing", landing);
        }

        static void BuildTrees(Transform world)
        {
            // Referencias altas para orientarse (§9.5); sus copas se ocultan si tapan al gato.
            Transform trees = Group("Árboles", world);
            foreach (Vector3 p in new[] { new Vector3(-3f, 0f, -5f), new Vector3(4f, 0f, 8f), new Vector3(-9f, 0f, -4f), new Vector3(11.5f, 0f, -6f) })
                PlaceTree(trees, p, 1f, crownCollider: true);
        }

        // ---------- Gato ----------

        static GameObject BuildCat(Vector3 position, float yaw)
        {
            var cat = new GameObject("Gato");
            cat.transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));

            var controller = cat.AddComponent<CharacterController>();
            controller.height = 0.85f;
            controller.radius = 0.18f;
            controller.center = new Vector3(0f, 0.425f, 0f);
            controller.stepOffset = 0.12f;
            controller.slopeLimit = 45f;
            controller.skinWidth = 0.02f;
            controller.minMoveDistance = 0f;

            // Ojos del modelo chibi (Art/scripts/gato_chibi.py): origen de la primera persona (INS),
            // en la superficie de la cara para que la cámara no vea el interior de la cabeza.
            Transform eyes = Group("Ojos", cat.transform);
            eyes.localPosition = new Vector3(0f, 0.6f, 0.2f);

            // Modelo de Blender (Art/scripts/gato_chibi.py): rig Humanoid, mira hacia +Z, pies en y = 0.
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(CatModelPath);
            if (model == null)
            {
                Debug.LogError($"[El Bosque] No se encontró {CatModelPath}; genera el modelo con Blender");
                return cat;
            }
            var visual = (GameObject)PrefabUtility.InstantiatePrefab(model, cat.transform);
            visual.name = "Visual";
            foreach (Renderer renderer in visual.GetComponentsInChildren<Renderer>())
                renderer.sharedMaterials = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(renderer.sharedMaterials, m => CharacterMat("Gato", m)));

            return cat;
        }

        /// <summary>Animator del modelo con el controlador del gato (CharacterImport) y su traductor de estados.</summary>
        static void AddCatAnimation(GameObject cat)
        {
            var animator = cat.GetComponentInChildren<Animator>();
            animator.runtimeAnimatorController = CharacterImport.LoadCatController();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            var animation = cat.AddComponent<CatAnimation>();
            SetRef(animation, "animator", animator);
            SetRef(animation, "motor", cat.GetComponent<CatMotor>());
            SetRef(animation, "combat", cat.GetComponent<ElBosque.Combat.CatCombat>());
            SetRef(animation, "health", cat.GetComponent<ElBosque.Combat.Health>());
            SetRef(animation, "pulse", cat.GetComponent<ElBosque.Resonance.ResonancePulse>());
            SetRef(animation, "interactor", cat.GetComponent<Interactor>());
            SetRef(animation, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(animation, "visual", animator.transform);
        }

        static Interactor WireCat(GameObject cat, Transform cameraTransform)
        {
            var controls = AssetDatabase.LoadAssetAtPath<InputActionAsset>(ControlsPath);
            if (controls == null) Debug.LogError($"[El Bosque] No se encontró {ControlsPath}");

            var input = cat.AddComponent<PlayerInputReader>();
            SetRef(input, "actions", controls);

            var motor = cat.AddComponent<CatMotor>();
            SetRef(motor, "input", input);
            SetRef(motor, "movementBasis", cameraTransform);

            var interactor = cat.AddComponent<Interactor>();
            SetRef(interactor, "input", input);
            SetRef(interactor, "motor", motor);
            return interactor;
        }

        static Camera BuildCamera(Transform target)
        {
            // Una sola cámara; los rigs solo proponen encuadres y el director decide (§11.1).
            var go = new GameObject("Cámara");
            go.tag = "MainCamera";
            var camera = go.AddComponent<Camera>();
            camera.nearClipPlane = 0.05f;
            camera.farClipPlane = 120f;
            go.AddComponent<AudioListener>();
            SetRef(go.AddComponent<CameraRigISO>(), "target", target);
            SetRef(go.AddComponent<CameraRigTER>(), "target", target);
            SetRef(go.AddComponent<OcclusionFader>(), "target", target);
            return camera;
        }

        static CameraDirector BuildDirector(Camera camera, GameObject cat)
        {
            var director = camera.gameObject.AddComponent<CameraDirector>();
            SetRef(director, "iso", camera.GetComponent<CameraRigISO>());
            SetRef(director, "ter", camera.GetComponent<CameraRigTER>());
            SetRef(director, "occlusion", camera.GetComponent<OcclusionFader>());
            SetRef(director, "motor", cat.GetComponent<CatMotor>());
            SetRef(director, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(director, "eyes", cat.transform.Find("Ojos"));
            SetRef(camera.gameObject.AddComponent<PixelView>(), "director", director);
            // El filtro de ampliación sin suavizar de URP solo se aplica con el posprocesado activo.
            UnityEngine.Rendering.Universal.CameraExtensions.GetUniversalAdditionalCameraData(camera).renderPostProcessing = true;
            return director;
        }

        // ---------- Utilidades ----------

        /// <summary>Prefijo de los identificadores persistentes de la escena que se construye.</summary>
        static string Ids = "sandbox";

        static string Id(string name) => $"{Ids}.{name}";

        static Transform Group(string name, Transform parent)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            return go.transform;
        }

        static GameObject Box(string name, Transform parent, Vector3 center, Vector3 size, Material material, float yaw = 0f)
        {
            return Primitive(PrimitiveType.Cube, name, parent, center, size, material, Quaternion.Euler(0f, yaw, 0f));
        }

        static GameObject Primitive(PrimitiveType type, string name, Transform parent, Vector3 position, Vector3 scale, Material material, Quaternion? rotation = null)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localRotation = rotation ?? Quaternion.identity;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = material;
            return go;
        }

        /// <summary>
        /// Material con el sombreado del juego (Shaders/Dibujo.shader): dos tonos, sombras duras y, si su
        /// nombre tiene dibujo, textura de 32×32 (PixelArt). Los bordes los dibuja el pase de pantalla.
        /// </summary>
        static Material Mat(string name, Color color, bool emissive = false)
        {
            color = PixelArt.Recolor(name, color);
            string path = $"{MaterialFolder}/{name}.mat";
            Shader shader = Shader.Find("ElBosque/Dibujo");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
            }
            material.SetColor("_BaseColor", color);
            material.SetColor("_EmissionColor", emissive ? color * 1.5f : Color.black);
            PixelArt.ApplyTexture(material, name, color);
            Viento.Configure(material, name);
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Versión dibujada de un material importado de Blender (personajes, mallas suaves).</summary>
        static Material CharacterMat(string character, Material source)
        {
            // Los personajes con textura sobre su UV (el gato de Tripo: CharacterImport le cambia el material del FBX por
            // «Gato Textura», con ElBosque/DibujoPersonaje) se quedan con el suyo.
            if (source != null && source.shader != null && source.shader.name == "ElBosque/DibujoPersonaje") return source;
            Color color = source.HasProperty("_BaseColor") ? source.GetColor("_BaseColor") : source.color;
            bool emissive = source.HasProperty("_EmissionColor") && source.GetColor("_EmissionColor").maxColorComponent > 0.01f;
            return Mat($"{character} {source.name}", color, emissive);
        }

        /// <summary>Pieza visual sin colisión propia (personajes provisionales, decorado fino).</summary>
        /// <summary>
        /// Libro sobre un atril bajo inclinado hacia −Z, por donde llega el lector: desde los ojos del
        /// gato se lee casi de frente en vez de rozando la mesa. <paramref name="top"/> es la superficie.
        /// </summary>
        static GameObject Lectern(Transform table, Material wood, string name, Vector3 top, Vector3 size, float yaw)
        {
            Quaternion turn = Quaternion.Euler(0f, yaw, 0f);
            Quaternion tilt = turn * Quaternion.Euler(-LecternTilt, 0f, 0f);
            Vector3 board = new Vector3(size.x + 0.04f, 0.015f, size.z + 0.03f);
            // El borde delantero apoya en la mesa y el trasero en un taco.
            float rad = LecternTilt * Mathf.Deg2Rad;
            Vector3 center = top + Vector3.up * (board.y / 2f * Mathf.Cos(rad) + board.z / 2f * Mathf.Sin(rad));
            Part(PrimitiveType.Cube, "Atril", table, center, board, wood, tilt);
            Vector3 back = center + tilt * new Vector3(0f, -board.y / 2f, board.z / 2f);
            Part(PrimitiveType.Cube, "Taco del atril", table, new Vector3(back.x, (top.y + back.y) / 2f, back.z), new Vector3(size.x, back.y - top.y, 0.02f), wood, turn);
            return Primitive(PrimitiveType.Cube, name, table, center + tilt * new Vector3(0f, (board.y + size.y) / 2f, 0f), size,
                Mat("Diario", new Color(0.3f, 0.32f, 0.5f)), tilt);
        }

        static GameObject Part(PrimitiveType type, string name, Transform parent, Vector3 position, Vector3 scale, Material material, Quaternion? rotation = null)
        {
            GameObject go = Primitive(type, name, parent, position, scale, material, rotation);
            Object.DestroyImmediate(go.GetComponent<Collider>());
            return go;
        }

        /// <summary>Volumen que solo bloquea el paso, sin dibujarse.</summary>
        static BoxCollider Blocker(string name, Transform parent, Vector3 center, Vector3 size)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = center;
            var box = go.AddComponent<BoxCollider>();
            box.size = size;
            return box;
        }

        static void SetRef(Object target, string field, Object value) => Set(target, field, p => p.objectReferenceValue = value);

        static void SetString(Object target, string field, string value) => Set(target, field, p => p.stringValue = value);

        static void SetInt(Object target, string field, int value) => Set(target, field, p => p.intValue = value);

        static void SetFloat(Object target, string field, float value) => Set(target, field, p => p.floatValue = value);

        static void Set(Object target, string field, System.Action<SerializedProperty> assign)
        {
            var serialized = new SerializedObject(target);
            SerializedProperty property = serialized.FindProperty(field);
            if (property == null)
            {
                Debug.LogError($"[El Bosque] {target.GetType().Name} no tiene el campo '{field}'");
                return;
            }
            assign(property);
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
