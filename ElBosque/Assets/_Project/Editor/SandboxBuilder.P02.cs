using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Parte de P02 del sandbox (§13.1): interfaz, diálogo y un área al suroeste con las
    /// interacciones del recorrido S01 y del molino a pequeña escala: recoger dos tablas, reparar
    /// un puente, empujar una caja por un carril y accionar una palanca. Mora espera junto a la
    /// puerta de la casa para la prueba «puerta junto a un NPC».
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string UiFolder = Root + "/UI";
        const string DataFolder = Root + "/Data";

        // ---------- Sistemas ----------

        static DialogueRunner BuildSystems(PlayerInputReader input, Interactor interactor, CameraDirector director, Camera camera)
        {
            var systems = new GameObject("Sistemas");
            var runner = systems.AddComponent<DialogueRunner>();
            SetRef(runner, "input", input);

            var hud = new GameObject("HUD");
            hud.transform.SetParent(systems.transform, false);
            var document = hud.AddComponent<UIDocument>();
            document.panelSettings = HudPanelSettings();
            document.visualTreeAsset = AssetDatabase.LoadAssetAtPath<VisualTreeAsset>(UiFolder + "/HUD.uxml");
            var view = hud.AddComponent<HudView>();
            SetRef(view, "interactor", interactor);
            SetRef(view, "input", input);
            SetRef(view, "dialogue", runner);
            SetRef(view, "director", director);
            SetRef(view, "playerHealth", input.GetComponent<ElBosque.Combat.Health>());
            SetRef(view, "worldCamera", camera);
            return runner;
        }

        static PanelSettings HudPanelSettings()
        {
            string path = UiFolder + "/PanelSettings.asset";
            var settings = AssetDatabase.LoadAssetAtPath<PanelSettings>(path);
            if (settings == null)
            {
                settings = ScriptableObject.CreateInstance<PanelSettings>();
                AssetDatabase.CreateAsset(settings, path);
            }
            settings.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>(UiFolder + "/ElBosqueTheme.tss");
            settings.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            settings.referenceResolution = new Vector2Int(1920, 1080);
            settings.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight;
            settings.match = 0.5f;
            EditorUtility.SetDirty(settings);
            return settings;
        }

        // ---------- Mora ----------

        static Transform BuildMora(Transform parent, DialogueRunner runner, Vector3 position, float yaw, DialogueAsset dialogue, string name = "Mora (provisional)")
        {
            Material fur = Mat("Mora pelaje", new Color(0.86f, 0.45f, 0.18f));
            Material cream = Mat("Mora crema", new Color(0.95f, 0.88f, 0.75f));
            Material dark = Mat("Mora oscuro", new Color(0.18f, 0.12f, 0.1f));

            // En el sandbox, junto a la puerta de la casa: desde el mismo punto se alcanzan los dos objetivos.
            Transform mora = Group(name, parent);
            mora.localPosition = position;
            mora.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var capsule = mora.gameObject.AddComponent<CapsuleCollider>();
            capsule.center = new Vector3(0f, 0.45f, 0f);
            capsule.height = 0.9f;
            capsule.radius = 0.2f;

            Transform body = Group("Visual", mora);
            Part(PrimitiveType.Capsule, "Piernas", body, new Vector3(0f, 0.16f, 0f), new Vector3(0.16f, 0.16f, 0.14f), dark);
            Part(PrimitiveType.Capsule, "Torso", body, new Vector3(0f, 0.45f, 0f), new Vector3(0.24f, 0.18f, 0.2f), fur);
            Part(PrimitiveType.Sphere, "Pecho", body, new Vector3(0f, 0.45f, 0.07f), new Vector3(0.15f, 0.2f, 0.1f), cream);
            Part(PrimitiveType.Sphere, "Cabeza", body, new Vector3(0f, 0.74f, 0f), new Vector3(0.24f, 0.22f, 0.22f), fur);
            Part(PrimitiveType.Cube, "Hocico", body, new Vector3(0f, 0.71f, 0.13f), new Vector3(0.09f, 0.08f, 0.12f), cream);
            Part(PrimitiveType.Sphere, "Nariz", body, new Vector3(0f, 0.72f, 0.2f), new Vector3(0.035f, 0.035f, 0.035f), dark);
            Part(PrimitiveType.Cube, "Oreja izq.", body, new Vector3(-0.08f, 0.88f, 0f), new Vector3(0.08f, 0.08f, 0.03f), fur, Quaternion.Euler(0f, 0f, 45f));
            Part(PrimitiveType.Cube, "Oreja der.", body, new Vector3(0.08f, 0.88f, 0f), new Vector3(0.08f, 0.08f, 0.03f), fur, Quaternion.Euler(0f, 0f, 45f));
            Part(PrimitiveType.Capsule, "Cola", body, new Vector3(0f, 0.3f, -0.2f), new Vector3(0.12f, 0.2f, 0.12f), fur, Quaternion.Euler(-60f, 0f, 0f));
            Part(PrimitiveType.Sphere, "Punta de la cola", body, new Vector3(0f, 0.42f, -0.36f), new Vector3(0.1f, 0.1f, 0.1f), cream);
            Part(PrimitiveType.Cube, "Mapa", body, new Vector3(0.15f, 0.42f, 0.1f), new Vector3(0.02f, 0.16f, 0.12f), Mat("Papel", new Color(0.92f, 0.86f, 0.7f)));

            Transform point = Group("Punto de interacción", mora);
            point.localPosition = new Vector3(0f, 0.5f, 0f);
            var talker = mora.gameObject.AddComponent<Talker>();
            SetString(talker, "displayName", "Mora");
            SetRef(talker, "dialogue", dialogue);
            SetRef(talker, "runner", runner);
            SetRef(talker, "point", point);
            return mora;
        }

        /// <summary>Líneas de C01.02 y la pregunta por Nara; la línea del puente es solo de prueba.</summary>
        static DialogueAsset MoraDialogue()
        {
            var nodes = new[]
            {
                Node("inicio", next: "menu", lines: new[]
                {
                    Line("", "Ayer juraría que este puente era más largo."),
                    Line("Tú", "¿Y hoy?"),
                    Line("", "Hoy prefiero cruzarlo antes de discutir con él."),
                }),
                Node("menu", choices: new[]
                {
                    Choice("¿Conoces a Nara?", "nara"),
                    Choice("¿Qué le pasa al puente del arroyo?", "puente"),
                    Choice("Quiero proteger un lugar.", "arraigo"),
                    Choice("Ayer aquí vivían Pip y Elio.", "explanada", requiresFlag: "amanecer"),
                    Choice("Nada más, gracias.", ""),
                }),
                Node("nara", next: "menu", setFlag: "pista_lira", lines: new[]
                {
                    Line("Tú", "Busco a Nara. ¿La conoces?"),
                    Line("", "Nara… No me suena."),
                    Line("", "Pero ese emblema de tu carta es de los campaneros. Pregúntale a Lira, en la biblioteca."),
                }),
                Node("puente", next: "menu", lines: new[]
                {
                    Line("", "La corriente se llevó dos tablas. Si las encuentras, encajan en su sitio."),
                }),
                // C02.03: el soporte portátil, su capacidad y el vínculo presente de Mora.
                Node("arraigo", next: "menu", setFlag: "mora_vinculo", giveItem: Item("Soporte", "soporte", "soporte portátil", "soportes portátiles"), lines: new[]
                {
                    Line("", "Este soporte puede sostener uno de dos lugares: el atajo del puente o el depósito."),
                    Line("", "Yo uso los dos, así que cuenta conmigo para confirmarlo. Antes de elegir, mira su ficha testigo."),
                }),
                Node("explanada", next: "menu", lines: new[]
                {
                    Line("Tú", "Ayer estaban aquí."),
                    Line("", "Yo no lo recuerdo. Pero esta marca la hice yo."),
                }),
            };
            return Dialogue("Mora_Puente", nodes);
        }

        /// <summary>Crea o actualiza el diálogo; empieza por el primer nodo.</summary>
        static DialogueAsset Dialogue(string assetName, params DialogueNode[] nodes)
        {
            string path = $"{DataFolder}/Dialogues/{assetName}.asset";
            var asset = AssetDatabase.LoadAssetAtPath<DialogueAsset>(path);
            if (asset == null)
            {
                asset = ScriptableObject.CreateInstance<DialogueAsset>();
                AssetDatabase.CreateAsset(asset, path);
            }
            asset.Nodes.Clear();
            asset.Nodes.AddRange(nodes);
            EditorUtility.SetDirty(asset);
            return asset;
        }

        static DialogueNode Node(string id, string next = "", string setFlag = "", DialogueLine[] lines = null, DialogueChoice[] choices = null, ItemDefinition giveItem = null)
        {
            var node = new DialogueNode { id = id, next = next, setFlag = setFlag, giveItem = giveItem };
            if (lines != null) node.lines.AddRange(lines);
            if (choices != null) node.choices.AddRange(choices);
            return node;
        }

        static DialogueLine Line(string speaker, string text) => new DialogueLine { speaker = speaker, text = text };

        static DialogueChoice Choice(string text, string target, string requiresFlag = "") => new DialogueChoice { text = text, target = target, requiresFlag = requiresFlag };

        // ---------- Área de interacciones ----------

        static void BuildP02Area(Transform world)
        {
            Transform area = Group("Área P02 (arroyo y mecanismos)", world);
            ItemDefinition plank = PlankItem();
            BuildStreamAndBridge(area, plank);
            BuildPocket(area);
            BuildPlankPickup(area, "Tabla 1", "sandbox.tabla_1", plank, new Vector3(-11.2f, 0.03f, -12.6f), 25f);
            BuildPlankPickup(area, "Tabla 2", "sandbox.tabla_2", plank, new Vector3(-15.2f, 0.03f, -13.4f), -40f);
            BuildRailCrate(area);
            BuildLeverAndGate(area);
        }

        static ItemDefinition PlankItem()
        {
            string path = DataFolder + "/Items/Tabla.asset";
            var item = AssetDatabase.LoadAssetAtPath<ItemDefinition>(path);
            if (item == null)
            {
                item = ScriptableObject.CreateInstance<ItemDefinition>();
                AssetDatabase.CreateAsset(item, path);
            }
            SetString(item, "id", "tabla");
            SetString(item, "displayName", "tabla");
            SetString(item, "pluralName", "tablas");
            return item;
        }

        static void BuildStreamAndBridge(Transform area, ItemDefinition plank)
        {
            // Arroyo de 1,6 m en z = -10. Solo es visual: lo que impide cruzar son volúmenes
            // invisibles, así nunca se cae a un hueco del que no se pueda salir sin salto.
            Transform stream = Group("Arroyo", area);
            Part(PrimitiveType.Cube, "Agua", stream, new Vector3(-13f, 0.012f, -10f), new Vector3(8.4f, 0.02f, 1.6f), Mat("Agua", new Color(0.24f, 0.45f, 0.6f)));
            Blocker("Orilla oeste (bloqueo)", stream, new Vector3(-15.4f, 0.6f, -10f), new Vector3(3.6f, 1.2f, 1.6f));
            Blocker("Orilla este (bloqueo)", stream, new Vector3(-10.6f, 0.6f, -10f), new Vector3(3.6f, 1.2f, 1.6f));
            BuildPlankBridge(area, new Vector3(-13f, 0f, -10f), 2.1f, 1.6f, Id("puente_arroyo"), plank);
        }

        /// <summary>
        /// Puente de tablones sobre un arroyo que corre en X, con dos tablones que faltan y un bloqueo
        /// en el hueco hasta repararlo con dos tablas (C01.02). Se cruza en Z.
        /// </summary>
        static RepairSpot BuildPlankBridge(Transform parent, Vector3 position, float span, float waterWidth, string id, ItemDefinition plank)
        {
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            Material newWood = Mat("Madera nueva", new Color(0.72f, 0.52f, 0.32f));
            Transform bridge = Group("Puente", parent);
            bridge.localPosition = position;
            Part(PrimitiveType.Cube, "Viga izq.", bridge, new Vector3(-0.5f, 0.04f, 0f), new Vector3(0.08f, 0.08f, span), wood);
            Part(PrimitiveType.Cube, "Viga der.", bridge, new Vector3(0.5f, 0.04f, 0f), new Vector3(0.08f, 0.08f, span), wood);

            // Tablones cada 0,4 m; faltan los dos que rodean el centro.
            Transform repaired = Group("Tablones nuevos", bridge);
            int count = Mathf.FloorToInt((span - 0.5f) / 0.4f) + 1;
            for (int i = 0; i < count; i++)
            {
                float z = (i - (count - 1) / 2f) * 0.4f;
                bool missing = i == count / 2 - 1 || i == count / 2 + 1;
                Part(PrimitiveType.Cube, missing ? "Tablón nuevo" : "Tablón", missing ? repaired : bridge, new Vector3(0f, 0.06f, z), new Vector3(1f, 0.04f, 0.3f), missing ? newWood : wood);
            }
            Transform broken = Group("Hueco visible", bridge);
            Part(PrimitiveType.Cube, "Tablón caído", broken, new Vector3(0.9f, 0.02f, 0.5f), new Vector3(0.7f, 0.04f, 0.25f), wood, Quaternion.Euler(0f, 35f, 8f));
            BoxCollider gap = Blocker("Hueco del puente (bloqueo)", bridge, new Vector3(0f, 0.6f, 0f), new Vector3(1.2f, 1.2f, waterWidth));

            Transform point = Group("Punto de reparación", bridge);
            point.localPosition = new Vector3(0f, 0.3f, -span / 2f + 0.1f);
            var repair = bridge.gameObject.AddComponent<RepairSpot>();
            SetString(repair, "persistentId", id);
            SetString(repair, "label", "puente");
            SetRef(repair, "requiredItem", plank);
            SetInt(repair, "requiredAmount", 2);
            SetRef(repair, "brokenVisual", broken.gameObject);
            SetRef(repair, "repairedVisual", repaired.gameObject);
            SetRef(repair, "blocker", gap);
            SetRef(repair, "point", point);
            return repair;
        }

        static void BuildPocket(Transform area)
        {
            // Recinto al norte del arroyo: solo se entra por el puente (o por la verja, desde dentro).
            Material hedge = Mat("Seto", new Color(0.22f, 0.36f, 0.2f));
            Transform pocket = Group("Recinto", area);
            const float h = 0.6f, t = 0.25f;
            Box("Seto oeste", pocket, new Vector3(-17.075f, h / 2, -6.85f), new Vector3(t, h, 4.7f), hedge);
            Box("Seto norte izq.", pocket, new Vector3(-15.4f, h / 2, -4.5f), new Vector3(3.6f, h, t), hedge);
            Box("Seto norte der.", pocket, new Vector3(-10.6f, h / 2, -4.5f), new Vector3(3.6f, h, t), hedge);
            Box("Seto este", pocket, new Vector3(-8.925f, h / 2, -6.85f), new Vector3(t, h, 4.7f), hedge);
        }

        static void BuildPlankPickup(Transform area, string name, string id, ItemDefinition item, Vector3 position, float yaw)
        {
            GameObject plank = Box(name, area, position, new Vector3(0.7f, 0.05f, 0.16f), Mat("Madera nueva", new Color(0.72f, 0.52f, 0.32f)), yaw);
            // Disparador: no estorba al caminar ni tapa la línea de visión.
            plank.GetComponent<BoxCollider>().isTrigger = true;
            var pickup = plank.AddComponent<Pickup>();
            SetString(pickup, "persistentId", id);
            SetRef(pickup, "item", item);
        }

        static void BuildRailCrate(Transform area)
        {
            // Carril de 4,2 m hacia +X con tope al final (§9.7: «un tope impide atascar la puerta»).
            Transform rail = Group("Carril", area);
            Transform start = Group("Inicio", rail);
            start.localPosition = new Vector3(-15.8f, 0f, -7.2f);
            Transform end = Group("Fin", rail);
            end.localPosition = new Vector3(-11.6f, 0f, -7.2f);
            Material iron = Mat("Hierro", new Color(0.3f, 0.3f, 0.33f));
            Part(PrimitiveType.Cube, "Raíl norte", rail, new Vector3(-13.7f, 0.01f, -7.0f), new Vector3(4.9f, 0.02f, 0.05f), iron);
            Part(PrimitiveType.Cube, "Raíl sur", rail, new Vector3(-13.7f, 0.01f, -7.4f), new Vector3(4.9f, 0.02f, 0.05f), iron);
            Box("Tope", rail, new Vector3(-11.24f, 0.15f, -7.2f), new Vector3(0.12f, 0.3f, 0.7f), iron);

            Transform crate = Group("Caja con asas", area);
            crate.localPosition = start.localPosition;
            GameObject body = Box("Cuerpo", crate, new Vector3(0f, 0.25f, 0f), new Vector3(0.6f, 0.5f, 0.6f), Mat("Caja", new Color(0.6f, 0.44f, 0.27f)));
            Part(PrimitiveType.Cube, "Asa", crate, new Vector3(-0.32f, 0.35f, 0f), new Vector3(0.04f, 0.05f, 0.3f), iron);

            var pushable = crate.gameObject.AddComponent<RailPushable>();
            SetString(pushable, "persistentId", "sandbox.caja_carril");
            SetRef(pushable, "railStart", start);
            SetRef(pushable, "railEnd", end);
            SetRef(pushable, "body", body.GetComponent<BoxCollider>());
        }

        static void BuildLeverAndGate(Transform area)
        {
            Material darkWood = Mat("Puerta", new Color(0.36f, 0.22f, 0.13f));
            GameObject gate = Box("Verja", area, new Vector3(-13f, 0.3f, -4.5f), new Vector3(1.2f, 0.6f, 0.25f), darkWood);
            var sliding = gate.AddComponent<SlidingGate>();

            Material iron = Mat("Hierro", new Color(0.3f, 0.3f, 0.33f));
            Transform lever = Group("Palanca", area);
            lever.localPosition = new Vector3(-10.2f, 0f, -5.2f);
            Box("Base", lever, new Vector3(0f, 0.1f, 0f), new Vector3(0.3f, 0.2f, 0.2f), iron);
            Transform pivot = Group("Eje", lever);
            pivot.localPosition = new Vector3(0f, 0.2f, 0f);
            Box("Vara", pivot, new Vector3(0f, 0.2f, 0f), new Vector3(0.05f, 0.4f, 0.05f), darkWood);
            Primitive(PrimitiveType.Sphere, "Pomo", pivot, new Vector3(0f, 0.42f, 0f), new Vector3(0.09f, 0.09f, 0.09f), Mat("Marca borde", new Color(0.95f, 0.78f, 0.25f), emissive: true));
            Transform point = Group("Punto de interacción", lever);
            point.localPosition = new Vector3(0f, 0.45f, 0f);

            var component = lever.gameObject.AddComponent<Lever>();
            SetString(component, "persistentId", "sandbox.palanca_verja");
            SetRef(component, "handle", pivot);
            SetRef(component, "point", point);
            UnityEventTools.AddPersistentListener(component.Activated, sliding.Open);
            EditorUtility.SetDirty(component);
        }
    }
}
