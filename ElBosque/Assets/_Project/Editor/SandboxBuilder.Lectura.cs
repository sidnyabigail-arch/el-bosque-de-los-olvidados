using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string PlateCopy = "valdara.molino.copia_placa";
        const string ArchiveCopy = "valdara.biblioteca.copia_aislada";

        [MenuItem("El Bosque/Valdara/Aplicar molino y lectura de Lira")]
        public static void ApplyLecturaValdara()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            PrepareJourneyReading(scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        /// <summary>
        /// Textos de la ronda 2 (C02.06, C04.01, C04.03, C04.05 y rótulo «Tú») sobre los diálogos ya instalados, sin
        /// reconstruir la escena. Idempotente. En la escena solo cambia el recordatorio de Lira: quien lo llama la guarda.
        /// </summary>
        [MenuItem("El Bosque/Valdara/Aplicar textos de Mora, Lira y testigos")] // también la ceremonia C04.04
        public static void ApplyTextosValdara()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            for (int i = 0; i < 3; i++) TestigoDialogue(i);
            MoraPlazaDialogue();
            MoraEntranceDialogue();

            var room = world.Find("Aldea/Biblioteca de Lira/Sala de lectura");
            var lira = room.Find("Puesto de Lira/Lira").GetComponent<Talker>();
            var dialogue = lira.Conversation;
            var cupboard = room.GetComponentsInChildren<InspectionPoint>(true).Single(x => x.PersistentId == "valdara.biblioteca.armario");
            dialogue.Nodes.RemoveAll(n => NodosDeDosCopias.Contains(n.id));
            dialogue.Nodes.InsertRange(0, DosCopiasDeLira(cupboard.InteractionPoint));
            var papers = room.Find("Mesa de cotejo/Carta de Alma y nota aislada");
            foreach (var node in DialogoDeLaFirma(papers.position))
            {
                int at = dialogue.Nodes.FindIndex(n => n.id == node.id);
                if (at >= 0) dialogue.Nodes[at] = node;
                else dialogue.Nodes.Add(node);
            }
            PreguntasDeNara(dialogue);
            AplicarNodosDeLaCeremonia(dialogue);
            ConsentimientoDeLaCeremonia();
            EditorUtility.SetDirty(dialogue);
            SetString(lira, "reminder", RecordatorioDeLira);

            foreach (var nombre in new[] { "Nara_ElSaludo", "Nara_LasDosTazas", "Nara_ElEscondite", "Nara_ElSendero" })
            {
                var nara = AssetDatabase.LoadAssetAtPath<DialogueAsset>($"{DataFolder}/Dialogues/{nombre}.asset");
                if (!nara) continue;
                foreach (var node in nara.Nodes)
                    foreach (var line in node.lines)
                        if (line.speaker == "Protagonista") line.speaker = "Tú";
                EditorUtility.SetDirty(nara);
            }
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
        }

        [MenuItem("El Bosque/Sandbox/Aplicar lectura al diario")]
        public static void ApplyDiarioSandbox()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.name != "Sandbox" || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Sandbox en edición.");
            var diary = scene.GetRootGameObjects()
                            .SelectMany(r => r.GetComponentsInChildren<InspectionPoint>(true))
                            .Single(r => r.PersistentId == "sandbox.diario");
            ConfigureBook(diary, "Diario", 2);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void PrepareJourneyReading(Transform world)
        {
            foreach (string platform in new[] { "PC", "Mobile" })
            {
                var renderer = AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.ScriptableRendererData>(
                    "Assets/Settings/" + platform + "_Renderer.asset");
                LuzRenderer.Asegura<ElBosque.Rendering.BookInkFeature>(renderer, "Tinta de los libros");
            }
            var room = world.Find("Aldea/Biblioteca de Lira/Sala de lectura");
            PrepareLibraryReading(room);
            AjustarCristalYLira(room);
            var diary =
                world.GetComponentsInChildren<InspectionPoint>(true).Single(x => x.PersistentId == "valdara.molino.diario");
            ConfigureBook(diary, "Diario", 2);
            var lever = world.GetComponentsInChildren<Lever>(true).Single(x => x.PersistentId == "valdara.molino.palanca");
            var knock = lever.GetComponent<MillMechanismSound>() ?? lever.gameObject.AddComponent<MillMechanismSound>();
            SetRef(knock, "lever", lever);
            SetRef(knock, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(knock, "crate",
                   world.GetComponentsInChildren<RailPushable>(true).Single(x => x.PersistentId == "valdara.molino.caja"));
            var patio = world.GetComponentsInChildren<Talker>(true).Single(
                t => t.Conversation && (t.Conversation.name == "Mora_Patio" || t.Conversation.name == "Mora_Placa"));
            patio.transform.localPosition = new Vector3(-1.45f, 0, -3.05f);
            SetRef(
                patio, "dialogue",
                Dialogue(
                    "Mora_Placa",
                    Node("inicio", next: "camino",
                         lines: new[] { Line("Tú", "Traje la copia. ¿Reconoces la marca?"),
                                        Line("",
                                             "Acerca la placa. Esta marca coincide con el camino del este de mi mapa.") }),
                    Node("camino", setFlag: "lira_espera",
                         lines: new[] { Line(
                             "", "Llévasela a Lira. Su biblioteca está en el árbol, al otro lado del puente.") }),
                    Node("ruta_anotada", lines: new[] { Line("", "Ya marqué el refugio. Lleva la cinta y el recibo al solar de Pip, al este de la plaza.") }),
                    Node("entrega", next: "recibido",
                         lines: new[] { Line("Tú", "Mira el sello y el cierre. La ficha que fijamos con Lira acompaña tres sacos de harina y uno de sal."),
                                        Line("", "Ese giro en el cordón… Lo vi cuando repartíamos. ¿Adónde los llevaban?") }),
                    Node("recibido", setFlag: "refugio_entregado",
                         lines: new[] { Line("Tú", "Al refugio de mantenimiento del este. Aquí está el recibo."),
                                        Line("", "Entonces alguien les lleva comida. Guarda el recibo. Volvamos por el puente de piedra. Voy a extender mi mapa junto al solar de Pip.") }),
                    Node("sin_copia",
                         lines: new[] { Line("", "¿Tienes la copia? El soporte necesita la placa original. La copia " +
                                                 "pequeña está junto al soporte, en el cuarto de mantenimiento.") })));
            ShippingDialogue(patio, ("refugio_entregado", "ruta_anotada", true), ("registro_refugios", "entrega", false));
            SetString(patio, "branchFlag", PlateCopy);
            SetString(patio, "branchNode", "sin_copia");
            SetString(patio, "reminder", "Lira te espera en la biblioteca del árbol, al otro lado del puente.");
            PreparePlazaTestigos(world);
            PrepareCeremoniaLira(world);
            PrepareFirmaNara(world);
            PrepareGardenPassage(world,false);
            PrepareMolinoIntuitivo(world);
            Transform doorway = world.Find("Aldea/Biblioteca de Lira/Umbral de entrada");
            var stairFoot = LibraryChild(doorway, "Pie de la escalera del árbol");
            stairFoot.localPosition = new Vector3(0,-.96f,-5.45f);
            var markers = Object.FindAnyObjectByType<VillageTalkMarkers>();
            if (markers)
                SetRefs(markers, "villagers",
                        world.GetComponentsInChildren<Talker>(true).Where(t => t.Conversation).ToArray());
            SetString(Object.FindAnyObjectByType<EndCardView>(), "endFlag", "protagonista_registrado");
        }

        static void PrepareLibraryReading(Transform room)
        {
            var spots = room.GetComponentsInChildren<InspectionPoint>(true);
            var table = spots.Single(x => x.PersistentId == "valdara.biblioteca.copias");
            Set(table, "readFromReach", p => p.boolValue = true);
            SetString(table, "requiredFlag", ArchiveCopy);
            ConfigureBook(table, "Registro", 3);
            var book = table.GetComponent<BookReading>();
            Set(book, "differingRows",
                p =>
                {
                    p.arraySize = 3;
                    for (int i = 0; i < 3; i++)
                        p.GetArrayElementAtIndex(i).intValue = i == 1 ? 0 : 1;
                });
            var notes = new[] { "Elio", "Sector este", "Torre de campanas" };
            Set(book, "discoveries",
                p =>
                {
                    p.arraySize = notes.Length;
                    for (int i = 0; i < notes.Length; i++)
                        p.GetArrayElementAtIndex(i).stringValue = notes[i];
                });
            SetString(book, "completeFlag", "biblioteca_cotejada");
            ConfigureBook(spots.Single(x => x.PersistentId == "valdara.biblioteca.atril"), "Atril", 1);

            var cupboard = spots.Single(x => x.PersistentId == "valdara.biblioteca.armario");
            if (!cupboard.transform.Find("Copia encuadernada"))
            {
                var volume = Group("Copia encuadernada", cupboard.transform);
                volume.localPosition = new Vector3(0, -.03f, -.045f);
                Part(PrimitiveType.Cube, "Hojas", volume, Vector3.zero, new Vector3(.29f, .046f, .21f),
                     Mat("Papel del registro", new Color(.86f, .72f, .52f)));
                var leather = Mat("Encuadernación de Lira", new Color(.25f, .13f, .12f));
                foreach (float y in new[] { -.027f, .027f })
                    Part(PrimitiveType.Cube, "Tapa", volume, new Vector3(0, y, 0), new Vector3(.30f, .009f, .22f), leather);
                var take = volume.gameObject.AddComponent<Pickup>();
                SetInt(take, "priority", 4);
                SetString(take, "persistentId", ArchiveCopy);
                SetRef(
                    take, "item",
                    Item("CopiaAisladaLira", "copia_aislada", "copia antigua del registro", "copias antiguas del registro"));
                Gate(cupboard.transform, volume.gameObject, "lira_placa", ArchiveCopy);
            }
            var post = room.Find("Puesto de Lira");
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var lira = post.Find("Lira");
            if (!lira)
            {
                lira = Group("Lira", post);
                lira.localRotation = Quaternion.Euler(0, 155, 0);
                var body = lira.gameObject.AddComponent<CapsuleCollider>();
                body.center = Vector3.up * .46f;
                body.height = .92f;
                body.radius = .20f;
                NpcModel(lira, "Lira");
                var talk = lira.gameObject.AddComponent<Talker>();
                var point = Group("Punto de interacción", lira);
                point.localPosition = Vector3.up * .55f;
                SetRef(talk, "point", point);
                SetRef(talk, "runner", runner);
                SetString(talk, "displayName", "Lira");
                AnimateNpc(lira, "Lira", runner);
                Gate(post, lira.gameObject, "lira_espera");
            }
            var npc = lira.GetComponent<Talker>();
            SetRef(npc, "dialogue", Dialogue("Lira_DosCopias", DosCopiasDeLira(cupboard.InteractionPoint)));
            SetString(npc, "reminder", RecordatorioDeLira);
            ShippingDialogue(npc, ("refugio_entregado", "constancia", true), ("registro_refugios", "recibo", true),
                            ("biblioteca_concluida", "cajones", true));
            PrepareShippingArchive(room, table);
            SetString(npc, "branchFlag", "biblioteca_cotejada");
            SetString(npc, "branchNode", "hallazgos");
            Set(npc, "branchWhenReached", p => p.boolValue = true);
        }

        // C04.01: en la primera visita, una sola anomalía (un nombre que ayer estaba y hoy no) y una sola tarea (traer la
        // copia vieja). La palabra «archivo», las fichas y el sello llegan después de que el jugador vea el nombre perdido.
        const string RecordatorioDeLira = "La copia vieja está en el armario del fondo. Llévala a la mesa, junto a la página de hoy.";
        internal static readonly string[] NodosDeDosCopias = { "inicio", "armario", "hallazgos", "recibo", "constancia", "cajones", "acuerdo" };

        static DialogueNode[] DosCopiasDeLira(Vector3 armario)
        {
            var pideLaCopia = Line("", "Tráeme la copia vieja del armario del fondo. Si el nombre sigue ahí, no lo he perdido yo.");
            pideLaCopia.gesture = "Senalar";
            pideLaCopia.aimGesture = true;
            pideLaCopia.gestureTarget = armario;
            return new[]
            {
                Node("inicio", next: "armario", lines: new[] {
                    Line("Tú", "Mora dice que esta marca viene del molino."),
                    Line("", "Ayer había un nombre junto a esta marca. Hoy no está."),
                    Line("Tú", "¿Quién lo borró?"),
                    Line("", "No lo sé. Y no es la primera vez.") }),
                Node("armario", setFlag: "lira_placa", lines: new[] { pideLaCopia }),
                Node("hallazgos", next: "acuerdo", lines: new[] {
                    Line("Tú", "La copia vieja dice Elio. Y habla de la torre de campanas."),
                    Line("", "Elio… No sé quién es. Pero el envío iba al este."),
                    Line("", "No sé cuál cuenta toda la verdad. Sí sé que una cambió después de que la guardara."),
                    Line("", "Esto no es una errata. Alguien está reescribiendo el pueblo.") }),
                Node("recibo", lines: new[] { Line("", "La ficha ya está a salvo. Mora llevaba esos repartos; está en el patio del molino.") }),
                Node("constancia", lines: new[] { Line("", "Guardamos el envío tal como llegó. Si mañana cambia, tendremos con qué compararlo.") }),
                // C04.02: «las etiquetas cambian al ser alcanzadas por una pulsación anunciada»; el sello de la ficha no cambia.
                Node("cajones", lines: new[] {
                    Line("", "Esto es el archivo: una ficha por envío. Cuando suena la campanilla, las etiquetas cambian; el sello grabado en la ficha, no."),
                    Line("", "Busca la ficha con el mismo sello que la cinta de Pip. Marca su estante y guárdala en la caja.") }),
                Node("acuerdo", next: "cajones", setFlag: "biblioteca_concluida", lines: new[] {
                    Line("", "Guardemos ambas. Si alguien vuelve a cambiar un nombre, habrá otra mano que lo señale.") }),
            };
        }

        static void ConfigureBook(InspectionPoint spot, string prefix, int count)
        {
            var book = spot.GetComponent<BookReading>() ?? spot.gameObject.AddComponent<BookReading>();
            SetRef(book, "desk", spot.transform);
            SetRef(book, "paperShader", AssetDatabase.LoadAssetAtPath<Shader>(Root + "/Shaders/FolioDeLectura.shader"));
            var faces = new Texture2D[count * 2];
            for (int i = 0; i < faces.Length; i++)
            {
                string name = prefix + (i / 2 + 1).ToString("00") + (i % 2 == 0 ? "a" : "b");
                faces[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/Art/Lectura/" + name + ".png");
                if (!faces[i])
                    throw new InvalidOperationException("Falta el folio " + name);
            }
            SetRefs(book, "folios", faces);
        }
    }
}
