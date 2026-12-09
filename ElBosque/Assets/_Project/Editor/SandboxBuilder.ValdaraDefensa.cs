using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Events;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
using Act = ElBosque.Mission.VillageCrisisStation.Action;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Valdara/Instalar despedidas y defensa de los puentes")]
        public static void ApplyVillageDefence()
        {
            var s = SceneManager.GetActiveScene();
            var w = GameObject.Find("Mundo");
            if (s.name != "Valdara" || !w)
                throw new InvalidOperationException("Abre la escena de Valdara.");
            BuildVillageDefence(w.transform);
            EditorSceneManager.MarkSceneDirty(s);
        }
        static void BuildVillageDefence(Transform world)
        {
            const string title = "Las despedidas y la defensa de Valdara";
            Remove(world, title);
            var manager = Group(title, world);
            var root = Group("Puestos de la comunidad", manager);
            var story = manager.gameObject.AddComponent<VillageCrisis>();
            SetRef(story, "chapterObjects", root.gameObject);
            var cat = Object.FindAnyObjectByType<CatMotor>();
            var cam = Object.FindAnyObjectByType<CameraDirector>();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            SetRef(story, "cat", cat);
            SetRef(story, "director", cam);
            SetRef(story, "dialogue", runner);
            SetRef(story, "saves", Object.FindAnyObjectByType<SaveSystem>());
            SetRef(story, "book", Object.FindAnyObjectByType<NotebookView>());
            SetRef(story, "daylight", Object.FindAnyObjectByType<TimeOfDay>());
            var art = AssetDatabase.LoadAssetAtPath<GameObject>(Root + "/Art/Models/RedDeValdara.fbx");
            if (!art)
                throw new InvalidOperationException("Falta el kit de la defensa RedDeValdara.");
            var parts = art.GetComponentsInChildren<MeshFilter>(true).ToDictionary(f => f.sharedMesh.name);
            Vector3 G(float x, float z) => OnGround(new Vector3(x, 0, z));
            Transform At(Transform parent, string name, Vector3 anchorPosition)
            {
                var t = Group(name, parent);
                t.position = anchorPosition;
                return t;
            }
            Transform P(Transform parent, string name, Vector3 local)
            {
                var t = Group(name, parent);
                t.localPosition = local;
                return t;
            }
            Transform Actor(Transform parent, string model, Vector3 pos, float yaw, string idle = "Reposo")
            {
                var actor = At(parent, model, pos);
                actor.rotation = Quaternion.Euler(0, yaw, 0);
                NpcModel(actor, model);
                AnimateNpc(actor, model, runner, idle);
                return actor;
            }
            Transform Mesh(Transform parent, string key, Vector3 local, float yaw = 0)
            {
                var child = P(parent, key, local);
                child.localRotation = Quaternion.Euler(0, yaw, 0);
                var src = parts[key];
                child.gameObject.AddComponent<MeshFilter>().sharedMesh = src.sharedMesh;
                var mats = src.GetComponent<MeshRenderer>()
                               .sharedMaterials
                               .Select(m =>
                                       {
                                           string asset = m.name switch { "Piedra" => "Torre de Nara Sillar 2",
                                                                          "Roble" => "MaderaCalida",
                                                                          "Nogal" => "Nogal de los sellos",
                                                                          "Hierro" => "Hierro del cierre de Brumo",
                                                                          "Laton" => "Latón gastado del cierre",
                                                                          "Papel" => "Cartulina del archivo",
                                                                          "Tinta" => "Corteza árbol",
                                                                          "Celeste" => "Cobre viejo del cierre",
                                                                          "Luz" => "Luz miel",
                                                                          "Raiz" => "Raíz blanca",
                                                                          _ => throw new InvalidOperationException(
                                                                              "Material del kit desconocido: " + m.name) };
                                           var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialFolder + "/" + asset + ".mat");
                                           if (!mat)
                                               throw new InvalidOperationException("Falta " + asset);
                                           return mat;
                                       })
                               .ToArray();
                child.gameObject.AddComponent<MeshRenderer>().sharedMaterials = mats;
                return child;
            }
            Transform Shadow(Transform parent, string sprite, Vector3 pos, Vector3 size, bool ground)
            {
                var t = P(parent, sprite, pos);
                var renderer = t.gameObject.AddComponent<SpriteRenderer>();
                renderer.sprite = AssetDatabase.LoadAssetAtPath<Sprite>(Root + "/Art/Models/CrisisValdara/" + sprite + ".png");
                if (!renderer.sprite)
                    throw new InvalidOperationException("Falta la silueta " + sprite);
                t.localScale = size;
                if (ground)
                    t.localRotation = Quaternion.Euler(90, 0, 0);
                return t;
            }
            VillageCrisisStation Use(Transform parent, Act action, int i = 0, Vector3? anchorPosition = null)
            {
                var t = P(parent, action + " " + i, anchorPosition ?? Vector3.up * .55f);
                var station = t.gameObject.AddComponent<VillageCrisisStation>();
                SetRef(station, "story", story);
                SetInt(station, "priority", 6);
                Set(station, "action", p => p.enumValueIndex = (int)action);
                SetInt(station, "index", i);
                SetString(station, "persistentId", VillageCrisis.Id(action, i));
                return station;
            }
            Transform Torch(Transform parent, Vector3 delta)
            {
                var torch = P(parent, "La mecha de señal", delta);
                Instrument(torch, "Farol_Viajero", scale: .78f);
                var flame = Instrument(torch, "Mecha_Encendida", Vector3.up * .29f, .72f);
                JardinLight(flame.transform, "Resplandor de la mecha", Vector3.zero, new Color(1, .72f, .35f), 1.3f, 3);
                return flame.transform;
            }
            Transform Passage(string n, Vector3 spot, string id, string label, string targetScene, string receptor, string visible,
                              string gate, string arrival, Vector3 catFeet)
            {
                var t = At(manager, n, spot);
                PutRegionPassage(t, id, label, targetScene, receptor, visible, gate,
                                 "La red de la plaza todavía no sostiene el pozo.", arrival, catFeet);
                return t;
            }
            var comeback = G(-4, -21.4f);
            var farPost = Passage("Mapa de la ruta al mirador", comeback, VillageCrisis.FromPeaks,
                                  "Volver por el camino del mirador", "CumbresEco", "cumbres.paso_a_valdara",
                                  VillageCrisis.StartFlag, "", VillageCrisis.StartFlag, G(-3.8f, -20.1f));
            var wellPost =
                Passage("Torno bajo el brocal", G(2.4f, .1f), VillageCrisis.ToUnderground, "Descender por la escalera del pozo",
                        "Subbosque", "subbosque.desde_pozo", VillageCrisis.Well, "", "", G(2.65f, -1.1f));
            var mountainSign = farPost.Find("Poste_Rumbos").gameObject;
            var wellSign = wellPost.Find("Poste_Rumbos").gameObject;
            SetRef(story, "mountainSign", mountainSign);
            SetRef(story, "wellSign", wellSign);
            mountainSign.SetActive(false);
            wellSign.SetActive(false);
            var fMora = At(root, "El puesto de mapas", G(7.25f, -1.5f));
            var mora = Actor(root, "Mora", G(8.05f, -.74f), 220);
            SetRef(story, "lateMora", mora);
            var brumoPost = world.Find("Banco de trabajo de Brumo");
            var carpenter = world.Find("Brumo");
            SetRef(story, "villageCarpenter", carpenter);
            SetRef(story, "carpenterRoutine", carpenter.GetComponent<VillageRoutine>());
            var workFeet = At(root, "Brumo frente a su banco", brumoPost.position + new Vector3(0, 0, -.34f));
            workFeet.rotation = brumoPost.rotation;
            SetRef(story, "workBenchFeet", workFeet);
            var fBrumo = At(root, "Banco del carpintero", brumoPost.position + new Vector3(.95f, 0, -.26f));
            var lira = world.Find("Aldea/Biblioteca de Lira/Sala de lectura/Puesto de Lira/Lira");
            var fLira = At(root, "La copia del registro exterior", lira.position + lira.forward * .55f);
            var timo = world.Find(GrupoClaridad + "/Timo en su casa");
            var fTimo = At(root, "El encargo sobre los puentes", timo.position + new Vector3(-.18f, 0, -.70f));
            var posts = new[] { fMora, fBrumo, fLira, fTimo };
            for (int i = 0; i < 4; i++)
            {
                var card = Mesh(posts[i], "ListaDeMechas", Vector3.zero);
                card.localScale = Vector3.one * .63f;
                Use(posts[i], Act.Goodbye, i);
            }
            SetRefs(story, "goodbyeMarkers", posts);
            var detector = At(root, "Detector de la plaza", G(4.18f, -1.60f));
            Instrument(detector, "Cadran_De_Presion", scale: 1.1f);
            var needle = Instrument(detector, "Indice_Grabado", Vector3.up * .34f).transform;
            SetRef(story, "detectorNeedle", needle);
            Use(detector, Act.Detector);
            var portrait = AddCutscene(root, "Las dos ventanas del taller", "", new CutsceneScript(), runner, cat.transform, "",
                                       Array.Empty<string>(), null, 0, 0);
            Set(portrait, "skippable", f => f.boolValue = false);
            SetRef(story, "windowPortrait", portrait);
            var audio = Group("Voces de la aldea", manager).gameObject.AddComponent<AudioSource>();
            audio.playOnAwake = false;
            audio.spatialBlend = .68f;
            audio.dopplerLevel = 0;
            audio.minDistance = 2.4f;
            audio.maxDistance = 18;
            SetRef(story, "storyVoice", audio);
            var clips =
                new[] { "OrdenDiurna", "PreguntaMaestra", "RecuerdaMaestra", "RespondeAprendiz", "PasoAprendiz", "PasoMaestra" }
                    .Select(n => AssetDatabase.LoadAssetAtPath<AudioClip>(Root + "/Audio/CrisisValdara/" + n + ".wav"))
                    .ToArray();
            if (clips.Any(c => !c))
                throw new InvalidOperationException("Faltan las voces del Conservador o del taller.");
            SetRefs(story, "voices", clips);
            var pair = At(root, "Las ventanas del taller de mechas", G(7.15f, 2.4f));
            SetRef(story, "crisisPair", pair);
            var apprentice = P(pair, "La ventana de Ciro", new Vector3(.58f, .06f, .15f));
            var master = P(pair, "La ventana de la maestra", new Vector3(-.65f, .06f, .15f));
            Mesh(apprentice, "VentanaDeOficio", Vector3.zero);
            Mesh(master, "VentanaDeOficio", Vector3.zero);
            var west = Mesh(master, "HojaDeLaVentana", new Vector3(-.47f, .90f, -.16f));
            var east = Mesh(apprentice, "HojaDeLaVentana", new Vector3(.47f, .90f, -.16f));
            east.localScale = new Vector3(-1, 1, 1);
            SetRefs(story, "windowLeaves", west, east);
            SetRefs(story, "windowShadows", Shadow(master, "Maestra", new Vector3(0, .94f, -.125f), Vector3.one * .67f, false),
                    Shadow(apprentice, "Aprendiz", new Vector3(0, .90f, -.125f), Vector3.one * .63f, false));
            SetRef(story, "windowFocus", P(pair, "Punto entre ventanas", new Vector3(0, 0, -.21f)));
            Mesh(apprentice, "ListaDeMechas", new Vector3(.24f, 0, -.45f));
            Instrument(master, "Caja_Aceite", new Vector3(-.2f, 0, -.48f), .68f);
            Torch(apprentice, Vector3.right * .38f);
            Torch(master, Vector3.left * .35f);
            SetRef(story, "apprentice", apprentice);
            Use(pair, Act.Name);
            var crisisRoots = At(root, "Raíces de la corrección diurna", G(6.2f, 1.8f));
            for (int i = 0; i < 4; i++)
            {
                var knot = Mesh(crisisRoots, "NudoDeRetorno", new Vector3(i * .89f, 0, i * .34f), i * 38);
                knot.localScale = new Vector3(1.4f, .64f, 1.55f);
            }
            SetRef(story, "crisisRoots", crisisRoots.gameObject);
            var nara = Actor(root, "Nara", G(-3.65f, -22.5f), 150);
            SetRef(story, "nara", nara);
            Use(nara, Act.Nara);
            var desk = At(root, "Mesa de preparación de la plaza", G(3.35f, -4.15f));
            var table = Mesh(desk, "TableroDeDefensa", Vector3.zero);
            var lampRest = P(desk, "Farol de ensayo y abrazadera", new Vector3(-1.27f, 0, .36f));
            var foot = Mesh(lampRest, "ConduccionDeCobre", Vector3.zero);
            foot.localScale = new Vector3(.8f, 1.1f, .8f);
            var lantern = P(lampRest, "Farol inclinado sobre su pie", Vector3.up * .36f);
            var flame = Torch(lantern, Vector3.zero);
            var clamp = Mesh(lantern, "AbrazaderaDelFarol", Vector3.up * .28f);
            clamp.localRotation = Quaternion.Euler(0, 0, 40);
            Use(lampRest, Act.RepairLamp, 0, new Vector3(0, .61f, -.24f));
            SetRef(story, "workshopLamp", lampRest);
            SetRef(story, "workshopGlow", flame.GetComponentInChildren<Light>(true));
            SetRef(story, "workshopFlame", flame);
            SetRef(story, "workshopClamp", clamp);
            Use(desk, Act.Return);
            Use(desk, Act.LampPlan, 0, new Vector3(-.64f, .69f, 0));
            Use(desk, Act.Defend, 0, new Vector3(0, .76f, .49f));
            Use(desk, Act.Upgrade, 0, new Vector3(.72f, .69f, 0));
            var walker = Actor(root, "Timo", G(4.68f, -4.23f), 210);
            SetRef(story, "previewWalker", walker);
            var preview = new[] { At(root, "Camino de prueba al sur", G(3.24f, -7.87f)),
                                  At(root, "Camino de prueba al nordeste", G(6.11f, -1.68f)) };
            SetRefs(story, "previewRoute", preview);
            SetRef(story, "previewBoard", table.gameObject);
            var trueBear = At(root, "Brumo repara la plaza", G(-3.56f, 4.15f));
            trueBear.rotation = Quaternion.Euler(0, 120, 0);
            SetRef(story, "realBrumo", trueBear);
            // El punto queda delante de sus manos para que el cuerpo de Brumo no tape su labor.
            Use(trueBear, Act.WitnessBrumo, 0, new Vector3(0, .6f, .90f));
            var escortMora = Actor(root, "Mora", G(5.3f, -4.4f), 0);
            SetRef(story, "evacuationMora", escortMora);
            var lampThreats = new Transform[2];
            var lamps = new Transform[2];
            var flames = new GameObject[2];
            var escorts = new Transform[2];
            var shelters = new Transform[2];
            var foes = new Corteza[2];
            var anchors = new[] { G(-4.0f, -26.2f), G(14.22f, 44.8f) };
            var positions = new[] { G(-4.35f, -24.9f), G(13.52f, 44.31f) };
            var goals = new[] { G(-2.68f, -21.05f), G(10.57f, 41.80f) };
            for (int i = 0; i < 2; i++)
            {
                var lamp = At(root, "Lámpara del puente " + i, anchors[i]);
                lamps[i] = lamp;
                flames[i] = Torch(lamp, Vector3.zero).gameObject;
                Use(lamp, Act.BridgeLamp, i);
                lampThreats[i] = Mesh(root, "NudoDeRetorno", Vector3.zero);
                lampThreats[i].localScale = new Vector3(.65f, .38f, 1.21f);
                escorts[i] = At(root, "Las dos luces de los evacuados " + i, positions[i]);
                Torch(escorts[i], Vector3.left * .36f + Vector3.up * .57f);
                Torch(escorts[i], Vector3.right * .38f + Vector3.up * .64f);
                Shadow(escorts[i], "Sombra", new Vector3(-.35f, .038f, 0), new Vector3(.68f, 1.29f, 1), true);
                Shadow(escorts[i], "Sombra", new Vector3(.41f, .040f, .08f), new Vector3(.66f, 1.17f, 1), true);
                Use(escorts[i], Act.Escort, i);
                shelters[i] = At(root, "Luces de la ventana del refugio " + i, goals[i]);
                Torch(shelters[i], Vector3.left * .3f + Vector3.up * .29f);
                Torch(shelters[i], Vector3.right * .3f + Vector3.up * .29f);
                foes[i] = BuildCorteza(root, cam, i == 0 ? G(-5.88f, -25.15f) : G(13.98f, 46.05f), i == 0 ? 0 : 165,
                                       "valdara.defensa.sin_botin_" + i, dropsFragment: false);
            }
            SetRefs(story, "lampThreats", lampThreats);
            SetRefs(story, "lamps", lamps);
            SetRefs(story, "lampFlames", flames);
            SetRefs(story, "escorts", escorts);
            SetRefs(story, "shelters", shelters);
            SetRefs(story, "enemies", foes);
            var house = At(root, "Vestíbulo y sótano de la casa comunal", new Vector3(179, 0, -40));
            SetRef(story, "houseDisplay", house.gameObject);
            var upper = P(house, "El vestíbulo", Vector3.zero);
            var lower = P(house, "El sótano", Vector3.right * 17);
            void Interior(Transform floor, bool vestibule)
            {
                Mesh(floor, "SueloDeSillar", Vector3.zero);
                Blocker("Losas del interior", floor, new Vector3(0, -.11f, 0), new Vector3(9, .22f, 7.85f));
                foreach (float sign in new[] { -1f, 1f })
                {
                    var side = Mesh(floor, "MuroDelSotano", new Vector3(sign * 4.4f, 0, 0), 90);
                    side.localScale = new Vector3(.85f, 1.2f, 1);
                    Blocker("Pared lateral", floor, new Vector3(sign * 4.42f, 1.18f, 0), new Vector3(.20f, 2.8f, 7.85f));
                    Mesh(floor, "MuroDelSotano", new Vector3(0, 0, sign * 3.8f));
                    Blocker("Muro del umbral", floor, new Vector3(0, 1.18f, sign * 3.86f), new Vector3(9, 2.8f, .2f));
                }
                JardinLight(floor, "Luz del techo", new Vector3(0, 2.6f, 0), new Color(.99f, .77f, .47f), 4.2f, 9.8f);
                if (!vestibule)
                    return;
                var z = P(floor, "Vestíbulo de la casa comunal", Vector3.zero);
                var box = z.gameObject.AddComponent<BoxCollider>();
                box.isTrigger = true;
                box.center = Vector3.up * 1.8f;
                box.size = new Vector3(9.4f, 4.5f, 8.2f);
                var zone = z.gameObject.AddComponent<CameraZone>();
                SetString(zone, "zoneId", "valdara.crisis.vestibulo");
                Set(zone, "frameEntrance", p => p.boolValue = true);
            }
            Interior(upper, true);
            Interior(lower, false);
            var hallDoor = At(root, "El picaporte de la casa comunal", G(0, 14.2f));
            Mesh(hallDoor, "ListaDeMechas", Vector3.zero);
            Use(hallDoor, Act.EnterHall);
            Use(upper, Act.LeaveHall, 0, new Vector3(0, .65f, -3.44f));
            Use(upper, Act.EnterCellar, 0, new Vector3(2.81f, .65f, 2.47f));
            Use(lower, Act.LeaveCellar, 0, new Vector3(0, .65f, -3.2f));
            var steps = new[] { At(root, "Delante de la casa comunal", G(0, 13.12f)),
                                P(upper, "Entrada segura", new Vector3(0, .04f, -2.63f)),
                                P(upper, "Junto al sótano", new Vector3(2.53f, .04f, 1.58f)),
                                P(lower, "Escalera del sótano", new Vector3(0, .04f, -2.38f)) };
            SetRefs(story, "roomSteps", steps);
            var echo = Actor(upper, "Brumo", upper.position + new Vector3(.1f, 0, 1.15f), 195, "Martillar");
            SetRef(story, "echoFigure", echo);
            Use(echo, Act.InspectEcho, 0, new Vector3(0, .63f, -.3f));
            var threshold = P(upper, "Surco repetido de la puerta", new Vector3(2.60f, .65f, 2.35f));
            Mesh(threshold, "ConduccionDeCobre", Vector3.down * .51f);
            var viewing = P(upper, "Ante los dos surcos", new Vector3(2.40f, .04f, 1.25f));
            viewing.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(threshold.position - viewing.position, Vector3.up));
            var inspection = threshold.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", "valdara.crisis.surco_de_la_casa");
            SetString(inspection, "label", "el surco de la puerta");
            SetString(inspection, "title", "Dos líneas en el umbral");
            SetString(inspection, "body",
                      "Una raíz sigue la muesca de la puerta presente. La otra lleva el mismo cerrojo a un marco que ya no está. " +
                          "Dos conductos alimentan el sótano.");
            SetString(inspection, "requiredFlag", "valdara_casa_frase_repetida");
            SetRef(inspection, "subject", threshold);
            SetRef(inspection, "actorPoint", viewing);
            SetRef(inspection, "director", cam);
            SetFloat(inspection, "readSeconds", .65f);
            SetInt(inspection, "priority", 5);
            UnityEventTools.AddPersistentListener(inspection.FirstReadClosed, story.ReadCellarDoor);
            var people = new[] { P(upper, "Mecha de una familia", new Vector3(-1.55f, 0, .6f)),
                                 P(upper, "Mecha de un vecino", new Vector3(-1.35f, 0, 1.3f)) };
            for (int i = 0; i < 2; i++)
                Torch(people[i], Vector3.up * .52f);
            Use(people[0], Act.DismissRefugees);
            SetRefs(story, "hallRefugees", people);
            SetRef(story, "refugeDoor", P(upper, "Paso a la calle", new Vector3(0, 0, -3.27f)));
            var pipes = new VillageCrisisConduit[2];
            for (int i = 0; i < 2; i++)
            {
                float x = i == 0 ? -2.2f : 2.2f;
                var pipe = P(lower, "Conducto " + i, new Vector3(x, 0, .85f));
                pipes[i] = pipe.gameObject.AddComponent<VillageCrisisConduit>();
                SetRef(pipes[i], "story", story);
                SetInt(pipes[i], "index", i);
                var knot = Mesh(pipe, "NudoDeRetorno", Vector3.zero);
                var volume = pipe.gameObject.AddComponent<BoxCollider>();
                volume.center = Vector3.up * .32f;
                volume.size = new Vector3(.68f, .65f, .68f);
                SetRef(pipes[i], "closedRoot", knot.gameObject);
                SetRef(pipes[i], "socket", Mesh(pipe, "ConduccionDeCobre", Vector3.zero).gameObject);
                var warning = Mesh(pipe, "AvisoDelConducto", Vector3.up * .03f);
                warning.localScale = Vector3.one * 1.87f;
                warning.gameObject.SetActive(false);
                SetRef(pipes[i], "warning", warning.gameObject);
            }
            SetRefs(story, "conduits", pipes);
            var posts3 = new Transform[3];
            var lamps3 = new GameObject[3];
            var traces = new GameObject[3];
            var bases = world.GetComponentsInChildren<Transform>(true)
                            .Where(t => t.name == "Base_Soporte" && t.parent && t.parent.name == "Plaza (mobiliario)")
                            .OrderBy(t => t.position.x)
                            .ToArray();
            if (bases.Length != 3)
                throw new InvalidOperationException("Faltan las tres bases de la plaza.");
            var ordered =
                new[] { bases[0], bases.OrderByDescending(t => t.position.z).First(), bases.OrderBy(t => t.position.z).First() };
            // Oeste y sureste quedan ambos al sur; se elige la base sureste por el signo de x.
            ordered[2] = bases.Where(t => t != ordered[0] && t != ordered[1]).Single();
            for (int i = 0; i < 3; i++)
            {
                posts3[i] = At(root, "Sector " + i, ordered[i].position);
                Use(posts3[i], Act.Support, i, Vector3.up * .63f);
                lamps3[i] = Torch(posts3[i], Vector3.up * .68f).gameObject;
                var trace = Mesh(posts3[i], "AvisoDelConducto", new Vector3(0, .035f, 0));
                trace.localScale = Vector3.one * 1.14f;
                traces[i] = trace.gameObject;
            }
            SetRefs(story, "sectorPosts", posts3);
            SetRefs(story, "sectorLights", lamps3);
            SetRefs(story, "sectorTraces", traces);
            Use(At(root, "La palanca del brocal", G(1.38f, -1.73f)), Act.Transfer);
            root.gameObject.SetActive(false);
        }
    }
}
