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
                         lines: new[] { Line("Tú", "Oí a Elio. Le decía a Pip que se quedara junto a la luz."),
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
            var gesture = Line("", "Trae la copia antigua del armario con apoyos de cerámica. En la mesa podrás cotejarla " +
                                   "con el registro de la raíz.");
            gesture.gesture = "Senalar";
            gesture.aimGesture = true;
            gesture.gestureTarget = cupboard.InteractionPoint;
            SetRef(
                npc, "dialogue",
                Dialogue(
                    "Lira_DosCopias",
                    Node("inicio", next: "armario",
                         lines: new[] { Line("Tú", "Mora reconoció esta marca. Viene del molino."),
                                        Line("", "Esta es la marca de los repartos. Ayer leí un nombre aquí. Hoy este " +
                                                 "registro deja el espacio vacío.") }),
                    Node("armario", setFlag: "lira_placa", lines: new[] { gesture }),
                    Node("hallazgos", next: "acuerdo",
                         lines: new
                         [] { Line("Tú", "La copia guardaba el nombre de Elio. El envío iba al sector este. Y alguien " +
                                         "debía hacer el relevo en la torre de campanas."),
                              Line("",
                                   "No sé cuál cuenta toda la verdad. Sí sé que una cambió después de que la guardara.") }),
                    Node("recibo", lines: new[] { Line("", "La ficha ya está a salvo. Mora conoce los repartos. La encontrarás en el patio del molino.") }),
                    Node("constancia", lines: new[] { Line("", "Guardamos el envío tal como llegó. Si el archivo lo corrige mañana, tendremos con qué compararlo.") }),
                    Node("cajones", lines: new[] { Line("", "Cuando oigas la campanilla, mira cómo la raíz recorre los tiradores. Cambia las etiquetas. El sello grabado en cada ficha permanece."),
                        Line("", "Trae las tres a la mesa y busca el mismo sello y cierre que lleva la cinta de Pip. Marca su estante y guarda la ficha en la caja.") }),
                    Node("acuerdo", next: "cajones", setFlag: "biblioteca_concluida",
                         lines: new[] { Line("", "Guardemos ambas. Si alguien vuelve a cambiar un nombre, quedará otra " +
                                                 "mano que pueda señalarlo.") })));
            SetString(npc, "reminder",
                      "El registro de la raíz está en la mesa y la copia antigua viene del armario. Compara los renglones " +
                      "de cada folio.");
            ShippingDialogue(npc, ("refugio_entregado", "constancia", true), ("registro_refugios", "recibo", true),
                            ("biblioteca_concluida", "cajones", true));
            PrepareShippingArchive(room, table);
            SetString(npc, "branchFlag", "biblioteca_cotejada");
            SetString(npc, "branchNode", "hallazgos");
            Set(npc, "branchWhenReached", p => p.boolValue = true);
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
