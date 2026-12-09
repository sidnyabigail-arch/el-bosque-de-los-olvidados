using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
using Quest = ElBosque.Mission.SwampInvestigation;
using Act = ElBosque.Mission.SwampStation.Action;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string SwampSet = "Expedición de Timo";
        [MenuItem("El Bosque/Pantano/Instalar expedición en la escena abierta")]
        public static void ApplySwampJourney()
        {
            var scene = SceneManager.GetActiveScene();
            Transform world = GameObject.Find("Mundo")?.transform;
            if (!world || (scene.name != "Valdara" && scene.name != "PantanoOlvido"))
                throw new InvalidOperationException("La expedición se instala en Valdara o en el Pantano.");
            PrepareSwampJourney(world, scene.name == "Valdara");
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void PrepareSwampJourney(Transform world, bool village)
        {
            Remove(world, SwampSet);
            var group = Group(SwampSet, world);
            group.localScale = new Vector3(1 / world.lossyScale.x, 1 / world.lossyScale.y, 1 / world.lossyScale.z);
            var quest = group.gameObject.AddComponent<Quest>();
            var cat = Object.FindAnyObjectByType<CatMotor>();
            SetRef(quest, "cat", cat.transform);
            var emitter = Group("Voz espacial del testimonio", group).gameObject.AddComponent<AudioSource>();
            emitter.playOnAwake = false;
            emitter.spatialBlend = .82f;
            emitter.dopplerLevel = 0;
            emitter.rolloffMode = AudioRolloffMode.Linear;
            emitter.minDistance = 1.5f;
            emitter.maxDistance = 9;
            SetRef(quest, "voice", emitter);
            foreach (var name in new[] { "Timo", "Mora", "Eira" })
            {
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(Root + "/Audio/Pantano/" + name + "Pantano.wav");
                if (!clip)
                    throw new InvalidOperationException("Falta el timbre de " + name + " en Audio/Pantano.");
                SetRef(quest, char.ToLowerInvariant(name[0]) + name.Substring(1) + "Call", clip);
            }
            var db = GardenDatabase();
            var tape = Evidence("VocesDelPantano", "voces_mora_eira", "Voces de la antesala",
                                "Tres contactos restituyen la grabación de Mora y Eira. El registro fechado de la " +
                                    "estación no concuerda con la versión corregida.",
                                Provenance.ProtectedAnchor);
            var memory = Evidence("MemoriaDelPantano", "testimonio_memoria", "El testimonio de Memoria",
                                  "La misma firma está en la bobina maestra y en el registro aislado de Lira. Una persona " +
                                      "registrada conserva su derecho a cambiar.",
                                  Provenance.ProtectedAnchor);
            foreach (var evidence in new[] { tape, memory })
                if (!db.Evidence.Contains(evidence))
                    db.Evidence.Add(evidence);
            EditorUtility.SetDirty(db);
            SetRef(quest, "tapeEvidence", tape);
            SetRef(quest, "memoryEvidence", memory);
            if (village)
            {
                PrepareSwampWorkshop(world, group, quest);
                return;
            }

            var systems = GameObject.Find("Sistemas");
            var saves = systems.GetComponent<SaveSystem>() ?? systems.AddComponent<SaveSystem>();
            SetRef(saves, "database", db);
            SetRef(saves, "player", cat);
            SetRef(saves, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(saves, "input", cat.GetComponent<PlayerInputReader>());
            SetString(saves, "fileName", "valdara_guardado.json");
            SetString(saves, "legacyScene", "Valdara");
            SetString(saves, "campaignFlag", Quest.Started);
            SetString(saves, "standaloneFile", "pantano_guardado.json");
            SetString(saves, "layout", "pantano-pasarelas-v1");
            PlaceSwampLaboratory(world, group, quest, cat);
        }

        // Este kit de instrumentos viaja entre Valdara y el Pantano. Sus materiales siguen la misma paleta que los hitos.
        const string SwampHardwarePath = Root + "/Art/Models/InstrumentosDelPantano.fbx";
        static GameObject Instrument(Transform parent, string pieceName, Vector3 local = default, float scale = 1)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(SwampHardwarePath);
            if (!model)
                throw new InvalidOperationException("Falta el kit de instrumentos de C06: " + SwampHardwarePath);
            var source = model.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(
                part => part.sharedMesh && part.sharedMesh.name == pieceName);
            if (!source)
                throw new InvalidOperationException("El kit de C06 no contiene " + pieceName);
            var item = Group(pieceName, parent);
            item.localPosition = local;
            item.localScale = Vector3.one * scale;
            item.gameObject.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
            var renderer = item.gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterials =
                source.GetComponent<MeshRenderer>().sharedMaterials.Select(material => PMat(material.name)).ToArray();
            return item.gameObject;
        }
        static Transform SwampProp(Transform group, string name, Vector3 worldPos)
        {
            var prop = Group(name, group);
            prop.position = worldPos;
            return prop;
        }
        static SwampStation SwampUse(Transform prop, Quest quest, Act action, string id, Vector3 localHandle, int index = 0)
        {
            var station = prop.gameObject.AddComponent<SwampStation>();
            Set(station, "action", p => p.enumValueIndex = (int)action);
            SetInt(station, "index", index);
            SetString(station, "persistentId", id);
            SetRef(station, "investigation", quest);
            var handle = Group("Punto de alcance", prop);
            handle.localPosition = localHandle;
            SetRef(station, "point", handle);
            SetInt(station, "priority", 3);
            return station;
        }

        // Widget de viaje compartido. Cada endpoint declara explícitamente el ID receptor en su destino.
        static RegionPassage PutRegionPassage(Transform prop, string id, string label, string destination, string receptor,
                                              string visible, string condition, string reason, string onArrival,
                                              Vector3 spot)
        {
            var travel = prop.gameObject.AddComponent<RegionPassage>();
            var arrive = SwampProp(prop, "Reaparición en el suelo", spot);
            var handle = Group("Borde del mapa", prop);
            handle.localPosition = new Vector3(0, .28f, -.07f);
            SetString(travel, "persistentId", id);
            SetInt(travel, "priority", 2);
            SetString(travel, "caption", label);
            SetString(travel, "destinationScene", destination);
            SetString(travel, "destinationId", receptor);
            SetString(travel, "required", visible);
            SetString(travel, "alsoRequired", condition);
            SetString(travel, "lockReason", reason);
            SetString(travel, "arrivingFlag", onArrival);
            SetRef(travel, "point", handle);
            SetRef(travel, "arrival", arrive);
            SetRef(travel, "cat", Object.FindAnyObjectByType<CatMotor>());
            SetRef(travel, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(travel, "saves", Object.FindAnyObjectByType<SaveSystem>());
            SetRef(travel, "database", GardenDatabase());
            Instrument(prop, "Poste_Rumbos");
            return travel;
        }

        static void PrepareSwampWorkshop(Transform world, Transform g, Quest q)
        {
            var timo = world.Find(GrupoClaridad + "/Timo en su casa");
            var lira = world.Find("Aldea/Biblioteca de Lira/Sala de lectura/Mesa de cotejo");
            var mora = world.Find("Plaza/Mora (plaza)/Mora");
            if (!timo || !lira || !mora)
                throw new InvalidOperationException("Falta Timo, Mora o la mesa aislada de la biblioteca.");
            var talker = world.Find("Aldea/Biblioteca de Lira/Sala de lectura/Puesto de Lira/Lira").GetComponent<Talker>();
            var dialogue = talker.Conversation;
            var branches = dialogue.Find("nara_rutas");
            var reminder = dialogue.Find("nara_mapa");
            if (branches != null && reminder != null)
            {
                branches.lines = new System.Collections.Generic.List<DialogueLine> {
                    Line("Tú", "La misma o abierta y las dos muescas. La nota es de Nara."),
                    Line("Lira", "El plano de la flor lleva a la fuente del Jardín. Timo, en el taller del alambique, " +
                                     "conoce el camino del Pantano.")
                };
                foreach (var node in new[] { branches, reminder })
                    node.choices = new System.Collections.Generic.List<DialogueChoice> {
                        Choice("¿Qué retiene la luz en el Jardín?", "nara_pista_jardin"),
                        Choice("¿De quién es la voz en el Pantano?", "nara_pista_pantano")
                    };
                dialogue.Nodes.RemoveAll(n => n.id == "nara_pista_jardin" || n.id == "nara_pista_pantano");
                dialogue.Nodes.Add(Node("nara_pista_jardin", setFlag: "jardin_mapa_elegido",
                                        lines: new[] { Line("Lira", "El plano de la flor está en el librero de la puerta. " +
                                                                        "La carta del Pantano también seguirá aquí.") }));
                dialogue.Nodes.Add(
                    Node("nara_pista_pantano", setFlag: "pantano_mapa_elegido",
                         lines: new[] { Line("Lira", "Ve al taller del alambique, al nordeste del pozo. Timo buscaba a " +
                                                         "alguien para acompañarlo. El plano del Jardín seguirá aquí.") }));
                EditorUtility.SetDirty(dialogue);
            }
            var villageSpeaker = timo.GetComponent<NpcAnimator>();
            if (!villageSpeaker)
                villageSpeaker = AnimateNpc(timo, "Timo", Object.FindAnyObjectByType<DialogueRunner>());
            SetRef(q, "timoAnimator", villageSpeaker);
            Vector3 center = timo.position;
            Transform W(string n, Vector3 v) => SwampProp(g, n, center + v);
            SwampUse(W("El encargo del inventor", new Vector3(-.13f, 0, -.25f)), q, Act.Timo, "valdara.pantano.timo",
                     Vector3.up * .55f);
            var lamp = W("Lámpara de viaje", new Vector3(1.28f, 0, -.28f));
            Instrument(lamp, "Farol_Viajero");
            var flame = Instrument(lamp, "Mecha_Encendida", Vector3.up * .36f);
            SetRef(q, "portableLamp", flame);
            SwampUse(lamp, q, Act.Fabricate, "valdara.pantano.lampara", Vector3.up * .38f);
            var food = W("Alforja y provisiones", new Vector3(-1.36f, 0, -.32f));
            Instrument(food, "Caja_Aceite");
            SwampUse(food, q, Act.Stow, "valdara.pantano.provisiones", Vector3.up * .28f);
            var table = W("Ruta de los refugios", new Vector3(-.95f, 0, -1.75f));
            SwampUse(table, q, Act.Map, "valdara.pantano.refugios", Vector3.up * .30f);
            PutRegionPassage(table, Quest.TimoMap, "Seguir las balizas del Pantano", "PantanoOlvido", Quest.Pier,
                             Quest.Assignment, Quest.Route,
                             "La mecha, las provisiones y la carta de los refugios preparan el regreso.", "",
                             center + new Vector3(-.30f, .05f, -1.05f));
            var refs = SwampProp(g, "Registro aislado de Lira", lira.TransformPoint(new Vector3(-.48f, .75f, -.42f)));
            Instrument(refs, "Bobina_De_Registro", scale: .85f);
            SwampUse(refs, q, Act.MasterStamp, "valdara.pantano.firma_bobina", new Vector3(0, .17f, -.17f));
            var book = SwampProp(g, "Pliego original de Memoria", lira.TransformPoint(new Vector3(.28f, .76f, -.55f)));
            Instrument(book, "Acta_Con_Sello");
            SwampUse(book, q, Act.ProtectedStamp, "valdara.pantano.firma_archivo", new Vector3(0, .08f, -.12f));
            var fit = SwampProp(g, "Alojamiento de cotejo", lira.TransformPoint(new Vector3(-.1f, .75f, -.64f)));
            SwampUse(fit, q, Act.Compare, "valdara.pantano.registro", new Vector3(0, .17f, -.17f));
            var recorder = SwampProp(g, "Fonógrafo de la plaza", mora.position + new Vector3(.88f, 0, -.35f));
            Instrument(recorder, "Auricular_De_Timon");
            SwampUse(recorder, q, Act.Mora, "valdara.pantano.mora", Vector3.up * .33f);
        }

        // Borde suroeste medido de la terraza. El corte entre tramos conserva la escalera del meandro.
        static void BuildChorusParapet(Transform world)
        {
            var baseModel = world.GetComponentsInChildren<MeshFilter>(true)
                .First(m => m.sharedMesh && m.sharedMesh.name == "Pilote_Atado");
            var materials = baseModel.GetComponent<MeshRenderer>().sharedMaterials;
            var mesh = baseModel.sharedMesh;
            const string name = "Parapeto de cuerda de la terraza del Coro";
            Remove(world, name);
            var rail = Group(name, world);
            // La seguridad del borde pertenece al mapa y funciona también al abrir la muestra aislada.
            rail.localScale = new Vector3(1f/world.lossyScale.x, 1f/world.lossyScale.y, 1f/world.lossyScale.z);
            Vector3 P(int x, int y) => rail.InverseTransformPoint(PantanoPx(x, y, .48f));
            void Span(Vector3[] path)
            {
                for (int i = 0; i < path.Length; i++)
                {
                    var post = Group("Pilote de amarre", rail);
                    float scale = .62f / mesh.bounds.size.y;
                    post.localScale = Vector3.one * scale;
                    post.localPosition = path[i] - new Vector3(mesh.bounds.center.x, mesh.bounds.min.y, mesh.bounds.center.z) * scale;
                    post.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
                    post.gameObject.AddComponent<MeshRenderer>().sharedMaterials = materials;
                    if (i == 0) continue;
                    var a = path[i-1];
                    var b = path[i];
                    var edge = b - a;
                    var center = (a + b) / 2;
                    var solid = Blocker("Baranda", rail, center + Vector3.up * .36f, new Vector3(.16f, .80f, edge.magnitude+.042f));
                    solid.transform.localRotation = Quaternion.LookRotation(edge);
                    foreach (float height in new[] {.25f, .52f})
                    {
                        var up = Vector3.up * height;
                        Hebra(rail, "Cabo de amarre", new[] {a+up, center+up-Vector3.up*.035f, b+up}, .040f, materials[0]);
                    }
                }
            }
            Span(new[] {P(311,170),P(315,177),P(350,194),P(410,207),P(445,211)});
            Span(new[] {P(535,217),P(586,219),P(598,210)});
        }

        static void PlaceSwampLaboratory(Transform world, Transform g, Quest q, CatMotor cat)
        {
            Vector3 At(float u, float v, float h = 0) => PantanoPx(u, v, h);
            Transform P(string n, float u, float v, float h = 0) => SwampProp(g, n, At(u, v, h));
            var old = world.Find("Hitos y construcciones");
            if (!old)
                throw new InvalidOperationException("Faltan los hitos medidos de Pantano.");
            var samples = old.GetComponentsInChildren<Examinable>(true)
                              .Where(demo => demo.PersistentId == "pantano.laboratorio.bobina" ||
                                             demo.PersistentId == "pantano.refugio.lampara")
                              .ToArray();
            SetRefs(q, "previewInspections", samples);
            var exhibit = old.Find("Timo_Explorador");
            if (exhibit)
                SetRef(q, "oldTimo", exhibit.gameObject);
            var dock = P("Poste de los refugios", 387, 858);
            PutRegionPassage(dock, Quest.Pier, "Volver al taller de Valdara", "Valdara", Quest.TimoMap, Quest.Started, "",
                             "", Quest.Started, At(395, 862) + Vector3.up * .03f);
            var companion = P("Timo en la pasarela", 401, 860);
            NpcModel(companion, "Timo");
            var npc = AnimateNpc(companion, "Timo", Object.FindAnyObjectByType<DialogueRunner>());
            SetRef(q, "timo", companion);
            SetRef(q, "timoAnimator", npc);
            Vector2Int[] marks = { new(401, 860), new(517, 820), new(613, 786), new(674, 750), new(691, 711),
                                   new(621, 684), new(585, 651), new(581, 612), new(544, 586), new(501, 574) };
            var path = marks.Select((v, i) => P("Paso de Timo " + (i + 1), v.x, v.y)).ToArray();
            Set(q, "timoWalk",
                p =>
                {
                    p.arraySize = path.Length;
                    for (int i = 0; i < path.Length; i++)
                        p.GetArrayElementAtIndex(i).objectReferenceValue = path[i];
                });
            SwampUse(companion, q, Act.Gesture, "pantano.voz.timo", Vector3.up * .45f);
            Remove(cat.transform, "Mecha encendida de la expedición");
            var lamp = Group("Mecha encendida de la expedición", cat.transform);
            lamp.localPosition = new Vector3(.29f, .42f, -.02f);
            Instrument(lamp, "Farol_Viajero", new Vector3(0, -.1f, 0), .6f);
            Instrument(lamp, "Mecha_Encendida", Vector3.up * .005f, .65f);
            var lampLight = lamp.gameObject.AddComponent<Light>();
            lampLight.type = LightType.Point;
            lampLight.range = 1.8f;
            lampLight.intensity = 1.5f;
            lampLight.color = new Color(1f, .78f, .44f);
            lampLight.shadows = LightShadows.None;
            SetRef(q, "portableLamp", lamp.gameObject);
            var window = P("La voz al otro lado del vidrio", 473, 552);
            SwampUse(window, q, Act.Window, "pantano.voz.caseta", Vector3.up * .56f);
            var trace = Group("Raíz de la ventana", window);
            Hebra(trace, "Recorrido de la voz",
                  new[] { new Vector3(0, .02f, -.68f), new Vector3(-.1f, .08f, -.39f), new Vector3(.02f, .29f, -.23f),
                          new Vector3(.1f, .76f, 0) },
                  .034f, PMat("MascaraLuz"));
            SetRef(q, "luminousRoot", trace.gameObject);
            SetRef(q, "window", window);
            var glint = Instrument(trace, "Mecha_Encendida", scale: .8f);
            SetRef(q, "movingGlint", glint.transform);
            var route = trace.GetComponentInChildren<LineRenderer>();
            Transform[] stops = new Transform[route.positionCount];
            for (int i = 0; i < stops.Length; i++)
            {
                stops[i] = Group("Nudo " + i, trace);
                stops[i].localPosition = route.GetPosition(i);
            }
            SetRefs(q, "glintRoute", stops);
            var ter = P("Umbral de la caseta", 493, 571);
            var zone = ter.gameObject.AddComponent<CameraZone>();
            ter.GetComponent<BoxCollider>().isTrigger = true;
            ter.GetComponent<BoxCollider>().size = new Vector3(4.8f, 2.6f, 3.2f);
            SetString(zone, "zoneId", "pantano.caseta");
            Set(zone, "openAir", v => v.boolValue = true);
            Set(zone, "frameEntrance", v => v.boolValue = true);
            ter.rotation = Quaternion.LookRotation(window.position - ter.position);
            var coil = P("Bobina de prueba", 1093, 339, .42f);
            Instrument(coil, "Bobina_Doblada");
            SwampUse(coil, q, Act.Coil, "pantano.antesala.bobina", Vector3.up * .32f);
            var reader = P("Lector de tres contactos", 1081, 319, .42f);
            Instrument(reader, "Lector_Tres");
            SwampUse(reader, q, Act.Mount, "pantano.antesala.lector", Vector3.up * .36f);
            var gauge = P("Aguja de orden pendiente", 1120, 318, .42f);
            Instrument(gauge, "Cadran_De_Presion");
            var needle = Instrument(gauge, "Indice_Grabado", Vector3.up * .316f);
            var gaugeStation = SwampUse(gauge, q, Act.Order, "pantano.antesala.aguja", Vector3.up * .36f);
            SetRef(gaugeStation, "movable", needle.transform);
            var replay = P("Auricular de la bobina", 1101, 318, .42f);
            Instrument(replay, "Auricular_De_Timon");
            SwampUse(replay, q, Act.Replay, "pantano.antesala.auricular", Vector3.up * .35f);
            for (int i = 0; i < 3; i++)
            {
                var contact =
                    SwampProp(g, "Contacto " + (i + 1), reader.position + new Vector3(-1.02f + i * .96f, 0, -.53f));
                Instrument(contact, "Asiento_Contacto_" + (i + 1));
                var handle = Instrument(contact, "Lengueta_Contacto", Vector3.up * .34f);
                SetRef(SwampUse(contact, q, Act.Contact, "pantano.antesala.contacto_" + (i + 1), Vector3.up * .39f, i),
                       "movable", handle.transform);
            }
            var safe = P("Tablas secas del refugio", 702, 277);
            safe.position += Vector3.up * .03f;
            var returnPost = P("El camino de vuelta de las tablas secas", 718, 286);
            PutRegionPassage(returnPost, Quest.Shelter, "Seguir los faroles de vuelta a Valdara", "Valdara", Quest.TimoMap,
                             Quest.Started, "", "", "", safe.position);
            var sign = returnPost.Find("Poste_Rumbos");
            // La pala de la señal conserva sus proporciones y sigue al alcance desde el mismo punto.
            float postHeight = sign.GetComponent<MeshFilter>().sharedMesh.bounds.size.y;
            float rise = Mathf.Max(0, 1.24f - postHeight);
            sign.localPosition += Vector3.up * rise;
            // El relieve de la flecha está modelado sobre la cara local −Z.
            sign.localRotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(returnPost.position - safe.position, Vector3.up));
            var support = sign.GetComponent<MeshRenderer>().sharedMaterials[0];
            Hebra(returnPost, "Mástil de la señal", new[] {Vector3.zero, Vector3.up * (rise + .07f)}, .063f, support);
            BuildChorusParapet(world);
            var chorus = new[] { P("Conducto del oeste", 526, 184, .48f), P("Conducto tallado", 607, 190, .48f),
                                 P("Conducto del este", 707, 189, .48f) };
            for (int i = 0; i < chorus.Length; i++)
            {
                var tube = chorus[i];
                var pipe = tube.gameObject.AddComponent<SwampChorusPipe>();
                var hit = tube.gameObject.AddComponent<BoxCollider>();
                hit.size = new Vector3(.51f, .81f, .4f);
                hit.center = Vector3.up * .40f;
                var shell = Group("Máscara hueca", tube);
                Instrument(shell, "Mascara_Valvula");
                var back = Instrument(tube, "Fenda_De_Laton", new Vector3(0, .31f, -.155f));
                var warning = Instrument(tube, "Onda_De_Descarga", Vector3.up * .025f);
                SetInt(pipe, "index", i);
                SetRef(pipe, "investigation", q);
                SetRef(pipe, "cat", cat);
                SetRef(pipe, "safeStep", safe);
                SetRef(pipe, "shell", shell);
                SetRef(pipe, "seam", back.transform);
                SetRef(pipe, "warning", warning.transform);
            }
            var plug = P("Palanca de descarga", 633, 206, .48f);
            var switcher = Instrument(plug, "Brazo_De_Descarga", Vector3.up * .48f);
            SetRef(SwampUse(plug, q, Act.Discharge, "pantano.coro.descarga", Vector3.up * .45f), "movable",
                   switcher.transform);
            var master = P("Banco de la sala interior", 1193, 259, .94f);
            var spool = Group("Bobina maestra protegida", master);
            Instrument(spool, "Bobina_De_Registro");
            SetRef(q, "masterCoil", spool.gameObject);
            var shutter = Group("Resguardo de la bobina", master);
            Instrument(shutter, "Resguardo_Interior");
            SetRef(q, "shutter", shutter);
            SwampUse(master, q, Act.Master, "pantano.laboratorio.maestra", Vector3.up * .39f);
        }
    }
}
