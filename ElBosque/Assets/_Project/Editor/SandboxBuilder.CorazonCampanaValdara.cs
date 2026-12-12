using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// El final en Valdara (paquete R7): la asamblea de C12.01–C12.02, el poste del arco norte hacia el Corazón Blanco, el
    /// vuelo del amanecer de C13.06 y el epílogo E01–E03. Todo cuelga de un único grupo, «El final de la campaña», que el
    /// menú borra y vuelve a montar: no toca piezas de otros capítulos. Las estaciones de los portavoces acompañan a cada
    /// personaje desde ese grupo (HeartStation.follow) sin colgarse de él.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string FinalValdara = "El final de la campaña";
        // Al pie sur del «Acceso sellado» (4,5; 58,4). El bloqueo del arco sigue en su sitio: el poste es el camino.
        static readonly Vector3 PosteDelArcoNorte = new Vector3(4.5f, 0f, 56.2f);
        static readonly Vector3 LlegadaDesdeElCorazon = new Vector3(4.5f, 0f, 54.4f);
        // La mesa de las dos tazas, delante de la puerta de Nara (Casita_A mira al este).
        static readonly Vector3 MesaDeNara = new Vector3(-14.3f, 0f, 19.5f);

        [MenuItem("El Bosque/Valdara/Instalar la asamblea, la salida al Corazón y el epílogo (R7)")]
        public static void InstalarFinalEnValdara() => Debug.Log("[El Bosque] " + InstalarFinalEnValdaraYGuardar());

        /// <summary>Monta el grupo en la Valdara abierta y la guarda. Devuelve un resumen.</summary>
        public static string InstalarFinalEnValdaraYGuardar()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            string report = BuildFinalEnValdara(world);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return report;
        }

        static string BuildFinalEnValdara(Transform world)
        {
            Remove(world, FinalValdara);
            var cat = Object.FindAnyObjectByType<CatMotor>();
            var director = Object.FindAnyObjectByType<CameraDirector>();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var saves = Object.FindAnyObjectByType<SaveSystem>();
            var crisis = world.GetComponentInChildren<VillageCrisis>(true);
            var mora = crisis ? (new SerializedObject(crisis).FindProperty("lateMora").objectReferenceValue as Component)?.transform : null;
            var brumo = world.Find("Brumo");
            var lira = world.Find("Aldea/Biblioteca de Lira/Sala de lectura/Puesto de Lira/Lira");
            var timo = world.Find(GrupoClaridad + "/Timo en su casa");
            var support = world.Find(GrupoClaridad + "/Derivación junto al pozo");
            var cabinTable = world.Find("Cabaña de Brumo/Mesa");
            var latch = world.Find("Cabaña de Brumo/Ajuar de la cabaña de huéspedes/Ventana del huésped/Cierre y manilla");
            var needed = new (string what, Object found)[]
            {
                ("el gato", cat), ("la cámara", director), ("el diálogo", runner), ("el guardado", saves),
                ("Mora junto al mapa", mora), ("Brumo", brumo), ("Lira en la sala de lectura", lira), ("Timo en su casa", timo),
                ("el soporte junto al pozo", support), ("la mesa de la cabaña", cabinTable), ("el cierre de la ventana", latch)
            };
            var missing = needed.Where(n => !n.found).Select(n => n.what).ToArray();
            if (missing.Length > 0)
                throw new InvalidOperationException("Falta en Valdara: " + string.Join(", ", missing));

            var root = Group(FinalValdara, world);
            var journey = root.gameObject.AddComponent<HeartJourney>();
            Set(journey, "inVillage", p => p.boolValue = true);
            SetRef(journey, "cat", cat);
            SetRef(journey, "director", director);
            SetRef(journey, "saves", saves);
            SetRef(journey, "database", GardenDatabase());
            SetRef(journey, "dialogue", runner);
            SetRef(journey, "assembly", FinalAsamblea());
            SetRefs(journey, "speakerTalks", Enumerable.Range(0, HeartJourney.Speakers.Length).Select(i => (Object)FinalPortavoz(i)).ToArray());
            SetRef(journey, "beforeDeparture", FinalNaraPartida());
            SetRef(journey, "letterTalk", EpilogoCarta());
            SetRef(journey, "arrival", EpilogoMesa());
            SetRef(journey, "future", EpilogoPuertas());

            Vector3 G(float x, float z) => OnGround(new Vector3(x, 0, z));
            float YawTo(Vector3 from, Vector3 to) => Mathf.Atan2(to.x - from.x, to.z - from.z) * Mathf.Rad2Deg;
            Transform Actor(Transform parent, string model, string label, Vector3 at, float yaw)
            {
                var actor = Group(label, parent);
                actor.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
                NpcModel(actor, model);
                AnimateNpc(actor, model, runner);
                return actor;
            }
            HeartStation Station(Transform parent, string name, HeartAction action, int index, Vector3 at, float reach,
                                 Transform follow = null)
            {
                var t = Group(name, parent);
                t.position = at;
                var station = t.gameObject.AddComponent<HeartStation>();
                SetRef(station, "journey", journey);
                Set(station, "action", p => p.enumValueIndex = (int)action);
                SetInt(station, "index", index);
                SetString(station, "persistentId", "valdara.final." + action.ToString().ToLowerInvariant() + "." + index);
                // Junto a un vecino, la acción del final gana a su «Hablar con…» mientras está disponible.
                SetInt(station, "priority", follow ? 8 : 3);
                var handle = Group("Punto de alcance", t);
                handle.localPosition = Vector3.up * reach;
                SetRef(station, "point", handle);
                if (follow)
                {
                    SetRef(station, "follow", follow);
                    Set(station, "followOffset", p => p.vector3Value = at - follow.position);
                }
                return station;
            }
            // Farol de viaje apoyado en el suelo: el origen del kit queda 0,27 m por debajo de la malla.
            GameObject Lantern(Transform parent, string name, Vector3 at, float scale = 1.6f)
            {
                var t = Group(name, parent);
                t.position = at;
                t.localScale = Vector3.one * scale;
                var body = Instrument(t, "Farol_Viajero");
                var bounds = body.GetComponent<MeshFilter>().sharedMesh.bounds;
                body.transform.localPosition = Vector3.down * bounds.min.y;
                Vector3 flame = bounds.center - Vector3.up * bounds.min.y;
                Instrument(t, "Mecha_Encendida", flame - Vector3.up * .03f);
                JardinLight(t, "Luz del farol", flame, new Color(1f, .74f, .42f), 1.4f, 3.2f);
                return t.gameObject;
            }

            // --- C12.01: la asamblea en la plaza. Nara junto al soporte; Elio y Pip, que vuelven del refugio, preguntan.
            var assembly = Group("Asamblea en la plaza", root);
            Vector3 middle = G(4.0f, -1.6f);
            Vector3 naraAt = G(3.4f, 0.9f), elioAt = G(1.3f, -2.9f), pipAt = G(1.8f, -4.15f);
            Actor(assembly, "Nara", "Nara en la asamblea", naraAt, YawTo(naraAt, middle));
            Actor(assembly, "Elio", "Elio en la asamblea", elioAt, YawTo(elioAt, middle));
            Actor(assembly, "Pip", "Pip en la asamblea", pipAt, YawTo(pipAt, middle));
            // Mora sigue junto a su mapa (VillageCrisis deja de moverla en cuanto se presenta la asamblea).
            Station(assembly, "Presentar las pruebas", HeartAction.Assembly, 0, mora.position, 1.0f, mora);
            Station(assembly, "Mora decide", HeartAction.Speaker, 0, mora.position, 1.0f, mora);
            Station(assembly, "Brumo decide", HeartAction.Speaker, 1, brumo.position, 1.0f, brumo);
            Station(assembly, "Lira decide", HeartAction.Speaker, 2, lira.position, 1.0f, lira);
            Station(assembly, "Timo decide", HeartAction.Speaker, 3, timo.position, 1.0f, timo);
            Station(assembly, "Los testimonios al soporte", HeartAction.Witness, 0, support.position, .95f, support);
            Station(assembly, "Nara antes de partir", HeartAction.Leave, 0, naraAt, 1.0f);
            Station(assembly, "La ruta de Mora", HeartAction.Depart, 0, mora.position, 1.0f, mora);
            // Un farol encendido junto a quien ya ha decidido: se ve desde lejos y no depende del color.
            var marks = Group("Faroles de quien ya decidió", assembly);
            SetRefs(journey, "decidedMarks",
                    Lantern(marks, "Farol de Mora", G(7.0f, 0.45f)),
                    Lantern(marks, "Farol de Brumo", G(-16.2f, 6.7f)),
                    Lantern(marks, "Farol de Lira", lira.position + new Vector3(.95f, 0, -.7f)),
                    Lantern(marks, "Farol de Timo", G(timo.position.x - .95f, timo.position.z - .55f)));
            SetRef(journey, "assemblyGroup", assembly.gameObject);

            // El soporte de la plaza sostiene desde ahora a la aldea: tres llamas sobre el bronce, una por testimonio.
            var glow = Group("Los testimonios en el soporte", root);
            glow.position = support.position;
            float top = support.GetComponentsInChildren<Renderer>(true)
                               .Where(r => Vector2.Distance(new Vector2(r.bounds.center.x, r.bounds.center.z),
                                                            new Vector2(support.position.x, support.position.z)) < .8f)
                               .Select(r => r.bounds.max.y).DefaultIfEmpty(support.position.y + 1.2f).Max() - support.position.y;
            for (int i = 0; i < 3; i++)
            {
                float a = i * 120f * Mathf.Deg2Rad;
                Instrument(glow, "Mecha_Encendida", new Vector3(Mathf.Sin(a) * .2f, top + .07f, Mathf.Cos(a) * .2f), 1.3f).name =
                    "Testimonio de " + HeartJourney.Names[i];
            }
            JardinLight(glow, "Luz de los testimonios", Vector3.up * (top + .35f), new Color(.95f, .9f, .78f), 1.8f, 5.5f);
            SetRef(journey, "supportGlow", glow.gameObject);

            // --- C12.02: el poste del arco norte y el farol de la ruta que marca Mora.
            var route = Group("Salida al Corazón Blanco", root);
            var post = Group("Poste del arco norte", route);
            // La cara del letrero (−z del kit) mira al sur, a quien llega desde la aldea; al volver, el gato mira a la aldea.
            post.SetPositionAndRotation(OnGround(PosteDelArcoNorte), Quaternion.identity);
            PutRegionPassage(post, HeartJourney.ValdaraGate, "Subir al Corazón Blanco", "CorazonBlanco", HeartJourney.HeartGate,
                             HeartJourney.Departure, "", "", "", OnGround(LlegadaDesdeElCorazon) + Vector3.up * .05f);
            post.Find("Reaparición en el suelo").rotation = Quaternion.Euler(0, 180, 0);
            SetRefs(journey, "routePieces", post.gameObject);
            SetRef(journey, "archLantern", Lantern(route, "Farol de la ruta de Mora", OnGround(PosteDelArcoNorte + new Vector3(.9f, 0, .25f))));

            // --- C13.06: el amanecer, al volver por el arco con el pacto restaurado.
            var dawn = BuildDawnFlight(root, cat, director);
            SetRef(journey, "dawnFlight", dawn.gameObject);

            // --- E01–E03: la cabaña, la carta, Timo y la mesa de Nara.
            var epilogue = Group("Epílogo", root);
            Station(epilogue, "El cierre de la ventana", HeartAction.Hinge, 0,
                    new Vector3(latch.position.x, cabinTable.position.y, latch.position.z), latch.position.y - cabinTable.position.y);
            float tableTop = cabinTable.GetComponentsInChildren<Renderer>(true).Select(r => r.bounds.max.y).DefaultIfEmpty(.5f).Max();
            var letter = Group("Carta para Alma", epilogue);
            letter.SetPositionAndRotation(new Vector3(cabinTable.position.x - .05f, tableTop, cabinTable.position.z), Quaternion.Euler(0, 12, 0));
            Instrument(letter, "Acta_Con_Sello");
            Station(epilogue, "Terminar la carta", HeartAction.Letter, 0, letter.position, .08f);
            SetRef(journey, "letterOnTable", letter.gameObject);
            var bag = Group("Alforja de Timo", epilogue);
            bag.SetPositionAndRotation(G(timo.position.x - 1.05f, timo.position.z - .2f), Quaternion.Euler(0, 200, 0));
            Instrument(bag, "Caja_Aceite");
            Station(epilogue, "La carta para Timo", HeartAction.Messenger, 0, timo.position, 1.0f, timo);
            SetRef(journey, "traveller", bag.gameObject);

            Vector3 table = G(MesaDeNara.x, MesaDeNara.z);
            var setting = Group("La mesa de las dos tazas", epilogue);
            setting.SetPositionAndRotation(table, Quaternion.Euler(0, 90, 0));
            EstanciaPiece("MesaDeLasDosTazas", setting, Vector3.zero, 0);
            Blocker("Mesa", setting, new Vector3(0, .31f, 0), new Vector3(1.59f, .62f, .8f));
            EstanciaPiece("TazaDelTaller", setting, new Vector3(-.3f, .808f, 0), 180);
            EstanciaPiece("TazaDelTaller", setting, new Vector3(.3f, .808f, 0), 0);
            EstanciaPiece("SillaDeNara", setting, new Vector3(0, 0, .72f), 180);
            EstanciaPiece("SillaDeNara", setting, new Vector3(0, 0, -.72f), 0);
            Vector3 naraHome = table + new Vector3(-.95f, 0, .45f);
            Actor(epilogue, "Nara", "Nara en casa", naraHome, YawTo(naraHome, table));
            Vector3 door = G(-16.2f, 19.0f);
            Station(epilogue, "La puerta de Nara", HeartAction.Visit, 0, door, .95f);
            var almaSeat = Group("Sitio de Alma en la mesa", epilogue);
            Vector3 seat = table + new Vector3(.95f, 0, -.4f);
            almaSeat.SetPositionAndRotation(seat, Quaternion.Euler(0, YawTo(seat, table), 0));
            var alma = Actor(epilogue, "Alma", "Alma", door + new Vector3(.6f, 0, -.7f), YawTo(door, table));
            SetRef(journey, "alma", alma);
            SetRef(journey, "almaSeat", almaSeat);
            Station(epilogue, "Sentarse a la mesa", HeartAction.Table, 0, table, .85f);
            Station(epilogue, "Acompañar a Alma", HeartAction.Home, 0, seat, 1.0f);
            SetRef(journey, "epilogueGroup", epilogue.gameObject);

            // HeartJourney.Display enciende cada grupo según la partida; guardados apagados no estorban a la búsqueda
            // del vuelo de bienvenida (FindAnyObjectByType<VillageFlyover>) ni aparecen un instante al cargar.
            assembly.gameObject.SetActive(false);
            glow.gameObject.SetActive(false);
            epilogue.gameObject.SetActive(false);
            dawn.gameObject.SetActive(false);
            return $"final en Valdara: {root.GetComponentsInChildren<HeartStation>(true).Length} estaciones, " +
                   $"poste en {post.position:F1}, mesa de Nara en {table:F1}, amanecer de {dawn.Seconds:0} s";
        }

        /// <summary>Pieza del kit EstanciaDeNara con la pintura de la torre de Nara (como la casa del Corazón).</summary>
        static Transform EstanciaPiece(string key, Transform parent, Vector3 local, float yaw)
        {
            var kit = AssetDatabase.LoadAssetAtPath<GameObject>(Root + "/Art/Models/EstanciaDeNara.fbx");
            var source = kit ? kit.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(f => f.sharedMesh.name == key) : null;
            if (!source) throw new InvalidOperationException("Falta " + key + " en EstanciaDeNara.fbx");
            var t = Group(key, parent);
            t.SetLocalPositionAndRotation(local, Quaternion.Euler(0, yaw, 0));
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
            t.gameObject.AddComponent<MeshRenderer>().sharedMaterials = source.GetComponent<MeshRenderer>().sharedMaterials
                .Select(m =>
                {
                    var paint = AssetDatabase.LoadAssetAtPath<Material>(MaterialFolder + "/Torre de Nara " + m.name + ".mat");
                    if (!paint) throw new InvalidOperationException("Falta el pigmento Torre de Nara " + m.name);
                    return paint;
                }).ToArray();
            return t;
        }

        /// <summary>
        /// C13.06 (unos 20 s): sale del arco norte mirando al cielo sobre el árbol y recorre los caminos y las casas cuyos
        /// nombres vuelven; termina bajando al gato. Con movimiento reducido no se monta: HeartJourney funde a negro con
        /// los mismos nombres.
        /// </summary>
        static VillageFlyover BuildDawnFlight(Transform root, CatMotor cat, CameraDirector director)
        {
            var dawn = Group("Amanecer sobre Valdara", root);
            var box = dawn.gameObject.AddComponent<BoxCollider>();
            box.isTrigger = true;
            Vector3 landing = OnGround(LlegadaDesdeElCorazon);
            box.center = landing + new Vector3(0, 1.5f, -.6f);
            box.size = new Vector3(8f, 3f, 6f);
            var flyover = dawn.gameObject.AddComponent<VillageFlyover>();
            SetString(flyover, "eventId", HeartJourney.DawnSeen);
            SetRef(flyover, "director", director);
            SetRef(flyover, "player", cat);
            SetRef(flyover, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(flyover, "skyMaterial", FlightSkyMaterial());
            Set(flyover, "landing", p => p.vector3Value = landing + Vector3.up * .05f);
            SetFloat(flyover, "landingYaw", 180f);
            Vector3 heart = new Vector3(84f, 40f, 208f);
            // El ala se extiende hacia el este desde el porche. Centrar la vista en las dos cubiertas.
            Vector3 pip = PipSectorCenter + new Vector3(1.6f, 1.35f, .2f);
            var routeKeys = new (Vector3 at, Vector3 look, float time, float flow, float fov)[]
            {
                // Detrás del gato, al pie del arco: el cielo de verdad sobre el árbol.
                (new Vector3(3.0f, 2.6f, 50.5f), heart, 0f, .5f, 50f),
                (new Vector3(6.0f, 9.0f, 52.0f), new Vector3(30f, 30f, 140f), 2.6f, 1f, 50f),
                // Los caminos y las casas, de norte a sur.
                (new Vector3(8.0f, 12.0f, 40.0f), TinkererCenter + new Vector3(0, 2.5f, 0), 5.0f, .4f, 44f),
                // El vuelo interpola los ángulos. Guiar el giro por el oeste antes de mirar a la plaza.
                (new Vector3(20f, 8.5f, 11.5f), pip, 8.2f, .52f, 44f),
                (new Vector3(18.7f, 8.2f, 3.7f), pip, 9.1f, .88f, 44f),
                (new Vector3(21f, 6.8f, -5.5f), pip, 10.12f, .65f, 44f),
                (new Vector3(12.5f, 6.5f, -6.0f), new Vector3(8.3f, .8f, 1.2f), 11.2f, .3f, 40f),
                (new Vector3(-26.0f, 12.0f, 20.0f), LibraryCenter + new Vector3(0, 9f, 0), 14.6f, .3f, 46f),
                (new Vector3(-12.5f, 6.5f, 12.0f), new Vector3(-19.5f, 2.0f, 19.5f), 17.6f, 0f, 42f),
            };
            Set(flyover, "waypoints", prop =>
            {
                prop.arraySize = routeKeys.Length;
                for (int i = 0; i < routeKeys.Length; i++)
                {
                    SerializedProperty w = prop.GetArrayElementAtIndex(i);
                    w.FindPropertyRelative("position").vector3Value = routeKeys[i].at;
                    w.FindPropertyRelative("lookAt").vector3Value = routeKeys[i].look;
                    w.FindPropertyRelative("time").floatValue = routeKeys[i].time;
                    w.FindPropertyRelative("flow").floatValue = routeKeys[i].flow;
                    w.FindPropertyRelative("fieldOfView").floatValue = routeKeys[i].fov;
                }
            });
            SetFloat(flyover, "seconds", 22f);
            SetFloat(flyover, "settleSeconds", 2.4f);
            SetString(flyover, "welcome", "amanece en");
            SetString(flyover, "title", "VALDARA");
            SetString(flyover, "subtitle", "Los caminos vuelven a unirse");
            var names = new (string text, float from, float to)[]
            {
                ("El taller de Timo", 5.0f, 7.6f),
                ("La casa de Pip y Elio", 8.2f, 10.35f),
                ("El puesto de mapas de Mora", 11.2f, 13.8f),
                ("La biblioteca de Lira", 14.6f, 17.0f),
                ("La casa de Nara", 17.6f, 19.6f),
            };
            Set(flyover, "places", prop =>
            {
                prop.arraySize = names.Length;
                for (int i = 0; i < names.Length; i++)
                {
                    SerializedProperty c = prop.GetArrayElementAtIndex(i);
                    c.FindPropertyRelative("text").stringValue = names[i].text;
                    c.FindPropertyRelative("from").floatValue = names[i].from;
                    c.FindPropertyRelative("to").floatValue = names[i].to;
                }
            });
            SetRef(flyover, "titleFont", TitleFont());
            SetRef(flyover, "smallCapsFont", SmallCapsFont());
            SetRef(flyover, "italicFont", ItalicFont());
            return flyover;
        }
    }
}
