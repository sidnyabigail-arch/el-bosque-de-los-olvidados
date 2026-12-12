using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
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
    /// La campaña del final en el Corazón Blanco (paquete R7): la llegada desde Valdara al pie de la subida, los dos claros
    /// de C12.03, el Conservador en la arena con los tres soportes de los nichos (C13.01 y C13.03), la casa copiada de
    /// C13.02, los engastes del sello (C13.05) y Nara en la zona segura del suroeste. Cuelga de «La campaña del Corazón»
    /// (más la casa, que monta HeartFalseKitchen aparte); el menú lo borra y lo vuelve a montar sin reconstruir la región.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string CampanaCorazon = "La campaña del Corazón";

        [MenuItem("El Bosque/Corazón Blanco/Instalar la campaña del final (R7)")]
        public static void InstalarCampanaCorazon() => Debug.Log("[El Bosque] " + InstalarCampanaCorazonYGuardar());

        /// <summary>Monta la campaña en el Corazón Blanco abierto y lo guarda. Devuelve un resumen.</summary>
        public static string InstalarCampanaCorazonYGuardar()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != CorazonPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre el Corazón Blanco en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            string report = BuildCorazonCampana(world);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return report;
        }

        static string BuildCorazonCampana(Transform world)
        {
            Remove(world, CampanaCorazon);
            // CGround lee las líneas del suelo que prepara BuildCorazonGround. El menú incremental las calcula sin construir nada.
            cEntrada = CEntradaLine();
            cEsteAlto = CEsteAltoLine();
            cEsteBajo = CEsteBajoLine();
            cArroyo = CArroyo();
            cCampanario = CPx(CCampanarioPixel.x, CCampanarioPixel.y, CFuera);
            CArroyoPrepara();
            var cat = Object.FindAnyObjectByType<CatMotor>();
            var director = Object.FindAnyObjectByType<CameraDirector>();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var systems = GameObject.Find("Sistemas");
            if (!cat || !director || !runner || !systems)
                throw new InvalidOperationException("Faltan el gato, la cámara, el diálogo o los sistemas del Corazón Blanco.");
            var health = cat.GetComponent<Health>();
            var database = GardenDatabase();

            // Guardado de campaña: con la partida acordada escribe en la partida de Valdara; antes, en la suya.
            var saves = systems.GetComponent<SaveSystem>();
            if (!saves) saves = systems.AddComponent<SaveSystem>();
            SetRef(saves, "database", database);
            SetRef(saves, "player", cat);
            SetRef(saves, "director", director);
            SetRef(saves, "input", cat.GetComponent<PlayerInputReader>());
            SetString(saves, "fileName", "valdara_guardado.json");
            SetString(saves, "legacyScene", "Valdara");
            SetString(saves, "campaignFlag", HeartJourney.Departure);
            SetString(saves, "standaloneFile", "corazon_guardado.json");
            SetString(saves, "layout", "corazon-campana-v1");

            var root = Group(CampanaCorazon, world);
            var journey = root.gameObject.AddComponent<HeartJourney>();
            Set(journey, "inVillage", p => p.boolValue = false);
            SetRef(journey, "cat", cat);
            SetRef(journey, "director", director);
            SetRef(journey, "saves", saves);
            SetRef(journey, "database", database);
            SetRef(journey, "dialogue", runner);
            SetRef(journey, "introduction", FinalEncuentro());
            SetRef(journey, "houseWelcome", FinalCasaCopiada());
            SetRef(journey, "renunciation", FinalRenuncia());

            Vector3 Out(float x, float z) => new Vector3(x, CGround(x, z), z);
            Vector3 In(float x, float z) => new Vector3(x, CArenaFloor(x, z), z);
            float YawTo(Vector3 from, Vector3 to) => Mathf.Atan2(to.x - from.x, to.z - from.z) * Mathf.Rad2Deg;
            Transform Spot(Transform parent, string name, Vector3 at, float yaw)
            {
                var t = Group(name, parent);
                t.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
                return t;
            }
            HeartStation Station(Transform parent, string name, HeartAction action, int index, Vector3 at, float reach)
            {
                var t = Group(name, parent);
                t.position = at;
                var station = t.gameObject.AddComponent<HeartStation>();
                SetRef(station, "journey", journey);
                Set(station, "action", p => p.enumValueIndex = (int)action);
                SetInt(station, "index", index);
                SetString(station, "persistentId", "corazon.final." + action.ToString().ToLowerInvariant() + "." + index);
                SetInt(station, "priority", 3);
                var handle = Group("Punto de alcance", t);
                handle.localPosition = Vector3.up * reach;
                SetRef(station, "point", handle);
                return station;
            }
            GameObject Lamp(Transform parent, string name, Vector3 at)
            {
                var lamp = Group(name, parent);
                lamp.position = at;
                CKit("Peana_Farol", lamp, Vector3.zero);
                CKit("Farol", lamp, Vector3.up * CPeanaAlto);
                CKit("Farol_Vidrio", lamp, Vector3.up * CPeanaAlto);
                JardinLight(lamp, "Luz del farol", Vector3.up * (CPeanaAlto + .32f), new Color(1f, .76f, .45f), 1.6f, 4.5f);
                return lamp.gameObject;
            }
            var aviso = MaterialDeEnsayo("Aviso de raíces", new Color(1f, 0.63f, 0.12f));
            var corteza = MaterialCorazonEnsayo("corteza parda");

            // --- Llegada y vuelta a Valdara, al pie de la subida (C12.02: se vuelve por el mismo camino).
            Vector3 foot = CSubida[CSubida.Length - 1];
            var route = Group("Camino de Valdara", root);
            var post = Group("Poste del pie de la subida", route);
            // La cara del letrero (−z del kit) mira al norte, a quien baja; al llegar, el gato mira cuesta arriba.
            post.SetPositionAndRotation(Out(foot.x + 1.5f, foot.z + .8f), Quaternion.Euler(0, 180, 0));
            PutRegionPassage(post, HeartJourney.HeartGate, "Volver a Valdara", "Valdara", HeartJourney.ValdaraGate,
                             HeartJourney.Departure, "", "", "", Out(foot.x, foot.z + 1.8f) + Vector3.up * .05f);
            var arrival = post.Find("Reaparición en el suelo");
            arrival.rotation = Quaternion.identity;
            Set(saves, "fallbacks", p =>
            {
                p.arraySize = 1;
                p.GetArrayElementAtIndex(0).FindPropertyRelative("flag").stringValue = HeartJourney.Departure;
                p.GetArrayElementAtIndex(0).FindPropertyRelative("point").objectReferenceValue = arrival;
            });

            // --- C12.03: dos claros con refugio y una defensa que marca el suelo antes de golpear.
            var clearingGroup = Group("Claros de la subida", root);
            var clearingSpecs = new (string name, Vector2 centre, Vector2 refuge, float refugeYaw, Vector2 conduit, Vector2 entry)[]
            {
                // Primero el de abajo (Claro B), luego el de arriba (Claro A). El conducto queda en la salida cuesta arriba.
                ("Claro de abajo (B)", new Vector2(4f, -55f), new Vector2(7.6f, -53.4f), 37f, new Vector2(2.4f, -51.6f), new Vector2(3.4f, -59.2f)),
                ("Claro de arriba (A)", new Vector2(-3f, -40f), new Vector2(-6.8f, -38.6f), -37f, new Vector2(-1.8f, -35.6f), new Vector2(-1.2f, -44.8f)),
            };
            var clearings = new HeartClearing[clearingSpecs.Length];
            for (int i = 0; i < clearingSpecs.Length; i++)
            {
                var spec = clearingSpecs[i];
                Vector3 centre = Out(spec.centre.x, spec.centre.y);
                var g = Group(spec.name, clearingGroup);
                g.position = centre;
                var shelter = Spot(g, "Refugio de desplazados", Out(spec.refuge.x, spec.refuge.y), spec.refugeYaw);
                CKit("Refugio_Piedra_A", shelter, Vector3.zero, 0f, .85f);
                // El frente del refugio es su −z: la puerta y el farol que pide la familia.
                Vector3 front = shelter.TransformPoint(new Vector3(-.35f, 0, -1.25f));
                Vector3 doorStep = shelter.TransformPoint(new Vector3(0, 0, -1.15f));
                var lamp = Lamp(g, "Farol junto a la puerta", Out(front.x, front.z));
                Vector3 conduitAt = Out(spec.conduit.x, spec.conduit.y);
                var conductor = CrearSoporteConservador(g, conduitAt, centre, "Conducto que corta la subida");
                conductor.ConservarRestaurado(false);
                var rootsAt = Group("Raíces de la defensa", g);
                rootsAt.position = conduitAt;
                var roots = rootsAt.gameObject.AddComponent<AtaquesConservador>();
                roots.Configurar(health, corteza, aviso);
                Vector3 entry = Out(spec.entry.x, spec.entry.y);
                var edge = Spot(g, "Borde seguro", entry + Vector3.up * .05f, YawTo(entry, centre));
                var clearing = g.gameObject.AddComponent<HeartClearing>();
                SetRef(clearing, "journey", journey);
                SetRef(clearing, "cat", cat);
                SetRef(clearing, "conductor", conductor);
                SetRef(clearing, "roots", roots);
                SetRef(clearing, "lamp", lamp);
                SetRef(clearing, "safeEdge", edge);
                SetInt(clearing, "number", i);
                lamp.SetActive(false);
                Station(g, "La puerta del refugio", HeartAction.Refuge, i, Out(doorStep.x, doorStep.z), .8f);
                Vector3 marks = Vector3.MoveTowards(conduitAt, centre, 1.1f);
                Station(g, "Las marcas del suelo", HeartAction.Defences, i, Out(marks.x, marks.z), .15f);
                Station(g, "Cruzar el claro", HeartAction.Encounter, i, entry, .8f);
                clearings[i] = clearing;
            }
            SetRefs(journey, "clearings", clearings.Cast<Object>().ToArray());

            // --- C12.04–C13.03: el Conservador en la arena, con un soporte en la boca de cada nicho.
            var defenceRoot = Group("El Conservador en el anillo", root);
            defenceRoot.position = new Vector3(0f, CArena, 0f);
            var defence = defenceRoot.gameObject.AddComponent<EnsayoConservador>();
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModeloConservador);
            var skinTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/Art/Textures/Personajes/conservador_sandbox_color.jpg");
            if (!model || !skinTexture) throw new InvalidOperationException("Falta la figura o la textura del Conservador.");
            var body = Group("El Conservador", defenceRoot);
            var (_, _, discX, discZ, _, discTop) = CSello[3];
            body.position = new Vector3(discX, discTop, discZ + .3f);
            var figure = (GameObject)Object.Instantiate(model, body, false);
            figure.name = "Figura";
            figure.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.Euler(0, 180, 0));
            var animator = figure.GetComponent<Animator>();
            if (!animator) animator = figure.AddComponent<Animator>();
            animator.runtimeAnimatorController = MovimientoDeEnsayo();
            animator.applyRootMotion = false;
            var skin = MaterialDeEnsayo("Conservador", Color.white, skinTexture);
            foreach (var mesh in figure.GetComponentsInChildren<SkinnedMeshRenderer>()) mesh.sharedMaterial = skin;
            var solid = body.gameObject.AddComponent<CapsuleCollider>();
            solid.radius = .55f;
            solid.height = 2.8f;
            solid.center = Vector3.up * 1.4f;
            var attacks = body.gameObject.AddComponent<AtaquesConservador>();
            attacks.Configurar(health, corteza, aviso);
            Vector3 retry = In(-.4f, -6.6f) + Vector3.up * .035f;
            var start = Spot(defenceRoot, "Punto de reintento", retry, 0f);

            var supports = new SoporteConservador[CNichos.Length];
            for (int i = 0; i < CNichos.Length; i++)
            {
                var n = CNichos[i];
                var niche = world.Find("Nichos de los soportes/" + $"{n.piece} ({n.name})");
                var whole = niche ? niche.Find("Soporte_Cristal") : null;
                var broken = niche ? niche.Find("Soporte_Cristal_Roto") : null;
                if (!whole || !broken) throw new InvalidOperationException("Faltan los cristales del " + n.name);
                Vector3 face = n.through ? Vector3.forward : new Vector3(Mathf.Sign(n.mouth.x), 0f, 0f);
                Vector3 into = Quaternion.Euler(0f, n.giro, 0f) * -face;
                Vector3 mouth = CNichoPunto(i, new Vector3(n.mouth.x, 0f, n.mouth.z));
                Vector3 stand = mouth - into * 1.0f;
                stand = In(stand.x, stand.z);
                // Fuera del grupo del Conservador: el soporte y su cristal siguen a la vista aunque no haya combate.
                var holder = Spot(root, "Soporte de " + HeartJourney.Names[i], stand, YawTo(stand, stand + into));
                // Lo que el gato golpea va colgado del soporte (CatCombat busca IDamageable en los padres).
                var segment = PiezaDeSoporte("Conducto_Tramo_A", holder, new Vector3(0f, 0f, .5f), 90f);
                var hit = segment.AddComponent<BoxCollider>();
                hit.center = new Vector3(0f, .25f, 0f);
                hit.size = new Vector3(1.55f, .5f, .65f);
                var plug = PiezaDeSoporte("Conducto_Boca", holder, new Vector3(0f, 0f, 1.0f), 90f);
                var glyph = PiezaDeSoporte("Zona_Segura_Glifo", holder, new Vector3(0f, .025f, 0f), 0f);
                glyph.transform.localScale = Vector3.one * 1.5f;
                var support = holder.gameObject.AddComponent<SoporteConservador>();
                support.Configurar(hit, broken.gameObject, whole.gameObject, glyph, plug);
                SetString(support, "testimonio", HeartJourney.Names[i]);
                // Guardado como en la pintura: cristales enteros. HeartJourney los rompe al empezar la campaña.
                support.ConservarRestaurado(false);
                supports[i] = support;
            }
            SetRef(defence, "gato", cat);
            SetRef(defence, "camara", director);
            SetRef(defence, "inicio", start);
            SetRef(defence, "figura", animator);
            SetRef(defence, "raices", attacks);
            SetRefs(defence, "soportes", supports.Cast<Object>().ToArray());
            Set(defence, "campaign", p => p.boolValue = true);
            SetRef(journey, "defence", defence);
            Station(defenceRoot, "Salir del anillo", HeartAction.Retreat, 0, In(-.4f, -7.9f), .4f);

            // El encuentro y la vuelta, al pie de la escalinata de la entrada del anillo.
            Vector3 stairs = CEscalinata;
            Station(root, "El círculo de raíces", HeartAction.MeetKeeper, 0, Out(stairs.x, stairs.z - 2.2f), 1.0f);
            Vector3 back = Out(stairs.x, stairs.z - 3.3f) + Vector3.up * .05f;
            SetRef(journey, "arenaReturn", Spot(root, "Borde del anillo", back, 0f));

            // Nara, detrás de la protección visible de la zona segura del suroeste, sostiene las conexiones.
            var naraGroup = Group("Nara en la zona segura", root);
            Vector3 zone = CZonaCentro(2) + Vector3.up * CZonaAlto;
            var nara = Spot(naraGroup, "Nara", zone, YawTo(zone, new Vector3(discX, 0, discZ)));
            NpcModel(nara, "Nara");
            AnimateNpc(nara, "Nara", runner);
            JardinLight(naraGroup, "Luz de las conexiones", zone + Vector3.up * 1.6f, new Color(.86f, .9f, 1f), 1.2f, 4f);
            SetRef(journey, "naraNiche", naraGroup.gameObject);

            // --- C13.05: tres engastes en el disco del sello y la campanilla.
            var seal = Group("Engastes del sello", root);
            var installed = new GameObject[3];
            for (int i = 0; i < 3; i++)
            {
                float a = (180f + (i - 1) * 38f) * Mathf.Deg2Rad;
                Vector3 at = new Vector3(discX + Mathf.Sin(a) * 1.12f, discTop, discZ + Mathf.Cos(a) * 1.12f);
                Station(seal, "Engaste de " + HeartJourney.Names[i], HeartAction.Principle, i, at, .2f);
                var piece = Group(HeartJourney.Names[i] + " en el sello", seal);
                piece.position = at;
                PiezaDeSoporte("Soporte_Cristal", piece, Vector3.zero, i * 40f).transform.localScale = Vector3.one * .32f;
                JardinLight(piece, "Luz del testimonio", Vector3.up * .35f, new Color(.95f, .92f, .8f), 1f, 2.5f);
                piece.gameObject.SetActive(false);
                installed[i] = piece.gameObject;
            }
            SetRefs(journey, "installedPrinciples", installed.Cast<Object>().ToArray());
            Station(seal, "El sello del árbol", HeartAction.LastSeal, 0, new Vector3(discX, discTop, discZ - .45f), .45f);

            // C13.06 en el árbol: luz cálida que solo se enciende con el pacto restaurado.
            var dawnA = JardinLight(root, "Amanecer en el árbol", new Vector3(0f, 9f, 6f), new Color(1f, .82f, .6f), 3f, 26f);
            var dawnB = JardinLight(root, "Amanecer sobre la arena", new Vector3(0f, 5f, -6f), new Color(1f, .88f, .7f), 2.2f, 18f);
            dawnA.enabled = dawnB.enabled = false;
            SetRefs(journey, "dawnLights", dawnA, dawnB);

            // --- C13.02: la casa que ofrece el archivo, lejos de la arena; solo existe mientras se investiga.
            var room = HeartFalseKitchen(world, out var entrance, out var window, out var cups, out var bell);
            Station(room, "La ventana", HeartAction.KitchenWindow, 0, window.position, 0f);
            Station(room, "Las tazas", HeartAction.KitchenCups, 0, cups.position, 0f);
            Station(room, "La campanilla de la mesa", HeartAction.FalseBell, 0, bell.position, .1f);
            Station(room, "Salir de la casa", HeartAction.LeaveHouse, 0, entrance.position - entrance.forward * .2f, .6f);
            SetRef(journey, "falseHouse", room);
            SetRef(journey, "houseDoor", entrance);
            room.gameObject.SetActive(false);
            defenceRoot.gameObject.SetActive(false);
            naraGroup.gameObject.SetActive(false);

            return $"campaña del Corazón: {root.GetComponentsInChildren<HeartStation>(true).Length + room.GetComponentsInChildren<HeartStation>(true).Length} " +
                   $"estaciones, {clearings.Length} claros, {supports.Length} soportes, llegada en {arrival.position:F1}";
        }
    }
}
