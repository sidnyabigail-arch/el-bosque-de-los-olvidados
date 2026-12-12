#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Regions.Archive;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.InputSystem.LowLevel;
using ElBosque.Cameras;
using System.Reflection;
using Q = ElBosque.Regions.Archive.ArchiveExpedition;

namespace ElBosque.DevTools
{
    public sealed class ArchiveJourneyTest : RecorridoConMandoTest
    {
        static string folder;
        static bool surrender;
        static string interiorSave;
        static bool workshop;
        static bool rescueOnly;
        static bool readerRoute;
        static bool skipReaderFilm;
        protected override string Title => "Subbosque · del pozo al lector";
        protected override string OutputFolder => folder;
        public static void Run(string path, bool giveRibbon)
        {
            folder = path;
            interiorSave = null;
            rescueOnly = false;
            surrender = giveRibbon;
            Directory.CreateDirectory(path);
            Launch<ArchiveJourneyTest>();
        }
        bool Ready(string id) => Spot(id) && Spot(id).GetAvailability(Interactor,out _) == Availability.Ready;
        IEnumerator Act(string id)
        {
            if(blocked) yield break;
            var point=Spot(id);
            yield return WaitFor(()=>Ready(id),3);
            if(!Check(point && Ready(id), "Acción disponible · "+id)){blocked=true;yield break;}
            point.Interact(Interactor);
            yield return Frames(2);
            if(talk.IsRunning) yield return Lines();
        }
        // Fijar el regreso abre el plano del mercado (C11.01): ciérralo antes de seguir, o el mando queda en Menu.
        IEnumerator ClosePlan()
        {
            if(blocked) yield break;
            yield return WaitFor(()=>SubbosquePlanoVista.Abierta,3);
            if(!Check(SubbosquePlanoVista.Abierta,"Fijar el regreso abre el plano del mercado")){blocked=true;yield break;}
            SubbosquePlanoVista.Cerrar();
            yield return WaitFor(()=>!SubbosquePlanoVista.Abierta && Reader.IsGameplay && !Motor.IsLocked,3);
            if(!Check(!SubbosquePlanoVista.Abierta && Reader.IsGameplay && !Motor.IsLocked,"Cerrar el plano devuelve el control al gato")) blocked=true;
        }
        IEnumerator WalkToStation(string id)
        {
            var point = Spot(id);
            yield return Use(point);
            if (blocked) yield break;
            if (point.HoldSeconds > 0)
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South), point.HoldSeconds + .2f);
            yield return Wait(.15f);
            if (talk.IsRunning) yield return Lines();
        }

        IEnumerator Read(string id)
        {
            if(blocked) yield break;
            var p=Spot(id) as ArchiveReading;
            if(!Check(p && Ready(id),"Lectura disponible · "+id)){blocked=true;yield break;}
            // En esta batería las distancias entre galerías se omiten. La cámara INS, el tiempo de lectura y el cierre son del juego.
            Motor.Teleport(p.ActorPosition+Vector3.up*.025f, Quaternion.LookRotation(Flat(p.SubjectPosition-p.ActorPosition)));
            // Al cambiar de galería, los volúmenes de cámara se actualizan en el siguiente paso de física.
            yield return new WaitForFixedUpdate();
            yield return Frames(2);
            bool photoRoom = id == Q.Emulsion || id == Q.Photo;
            yield return WaitFor(() => director.CanInspect && (!photoRoom || ControlsInRoom(Q.PhotoRoom)), 5);
            p.Interact(Interactor);
            yield return WaitFor(()=>director.ActiveInspection==p && director.IsCameraSafe,5);
            if(!Check(director.ActiveInspection==p,"INS encuadra "+id)){blocked=true;yield break;}
            yield return Wait(1.35f);
            director.CloseInspection();
            yield return WaitFor(()=>director.CanInspect,3);
            Check(p.WasRead,"Se conservó la lectura · "+id);
        }
        public static void RunPhoto(string path, string save) => RunInterior(path, save, false);
        public static void RunWorkshop(string path, string save) => RunInterior(path, save, true);

        public static void RunRescue(string path, string save) => RunInterior(path, save, false, true);

        public static void RunReader(string path, string save, bool skipFilm = true)
        {
            skipReaderFilm = skipFilm;
            RunInterior(path, save, false, reader: true);
        }

        static void RunInterior(string path, string save, bool visitWorkshop, bool rescue = false, bool reader = false)
        {
            folder = path;
            interiorSave = save;
            workshop = visitWorkshop;
            rescueOnly = rescue;
            readerRoute = reader;
            surrender = false;
            Directory.CreateDirectory(path);
            Launch<ArchiveJourneyTest>();
        }

        IEnumerator InspectPhoto(string id, string shot)
        {
            var reading = Spot(id) as ArchiveReading;
            yield return Use(reading);
            if (blocked) yield break;
            yield return WaitFor(() => director.ActiveInspection == reading && director.IsCameraSafe, 5);
            if (!Check(director.ActiveInspection == reading && director.IsCameraSafe, "INS · " + id))
            {
                blocked = true;
                yield break;
            }
            yield return Wait(1.4f);
            yield return Photo(shot);
            yield return Press(GamepadButton.East);
            yield return CheckRoomControl(Q.PhotoRoom, -reading.transform.forward, "Cerrar INS · " + id);
            if (blocked) yield break;
            if (!Check(reading.WasRead && Q.Has(id), "Lectura cerrada con mando · " + id)) blocked = true;
        }

        IEnumerator WalkInterior()
        {
            var save = FindAnyObjectByType<SaveSystem>();
            var db = (GameDatabase)typeof(SaveSystem).GetField("database", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(save);
            if (!Check(SaveSystem.LoadFile(interiorSave, "Subbosque", db), "Partida de entrada cargada con SaveSystem")) yield break;
            yield return WaitFor(() => !save, 40);
            yield return Frames(15);
            Bind();
            if (!Check(Q.Has(CeremonyStation.Registered) && Q.Evidence("foto_alma_nara"),
                "La firma y la foto exterior proceden de la partida de entrada")) yield break;
            if (readerRoute)
            {
                yield return WalkReader();
                yield break;
            }
            if (SceneManager.GetActiveScene().name == "Valdara")
            {
                var well = Spot(Q.HomeGate);
                yield return WaitFor(() => director.CanInspect && Ready(Q.HomeGate), 6);
                if (!Check(well && Ready(Q.HomeGate) && !Q.Has(Q.Started),
                    "El guardado de la defensa permite bajar por el pozo antes del rescate")) yield break;
                yield return Use(well);
                if (blocked) yield break;
                yield return WaitFor(() => SceneManager.GetActiveScene().name == "Subbosque", 40);
                if (!Check(SceneManager.GetActiveScene().name == "Subbosque", "El pozo conduce al Subbosque")) yield break;
                yield return Frames(15);
                Bind();
                yield return WaitFor(() => director.CanInspect && !Motor.IsLocked && Q.Has(Q.Started), 8);
                yield return Campaign();
                yield break;
            }
            if (rescueOnly)
            {
                if (Q.Has(Q.Rescued) && !Q.Has(Q.Emulsion))
                {
                    var archive = FindAnyObjectByType<Q>();
                    if (Flat(Motor.transform.position - Spot(Q.Well).InteractionPoint).magnitude < 5f)
                        yield return WalkFromPost(archive);
                    else
                        yield return WalkPhotoToWorkshop();
                }
                else Check(false, "Se necesita el guardado del pozo de Valdara o el de la calle oeste antes de C11.03");
                yield break;
            }
            yield return VisitInterior();
        }

        IEnumerator WalkReader()
        {
            if (!Check(SceneManager.GetActiveScene().name == "Subbosque" && Q.Evidence(Q.Nara) && Q.Evidence(Q.Order)
                && !Q.Has(Q.Read) && !Q.Has(Q.ReaderReady), "Registro de Nara y orden presentes; el lector sigue pendiente")) yield break;
            yield return Route("De la calle del taller al mosaico por el puente de los estandartes",
                P(-10.02f, 6.97f), P(-7.94f, 8.69f), P(-5.61f, 8.22f), P(-3.72f, 5.93f),
                P(-1.88f, 3.71f), P(-.57f, 1.50f));
            if (blocked) yield break;
            var bridge = new[] { P(.03f, -2.45f), P(.43f, -3.76f), P(.83f, -4.87f), P(1.41f, -5.68f),
                P(1.62f, -6.34f), P(1.77f, -6.84f), P(2.16f, -7.65f), P(2.82f, -9.31f) };
            yield return Route("Ramal del mosaico al andén del lector", bridge);
            if (blocked) yield break;
            for (int i = 0; i < Q.Testimonies.Length; i++)
            {
                if (!Check(!Q.Has(Q.Inserted(i)), "Atril vacío · " + Q.Testimonies[i])) yield break;
                yield return WalkToStation("subbosque.colocar_" + Q.Testimonies[i]);
                if (blocked || !Check(Q.Has(Q.Inserted(i)), "Testimonio depositado · " + Q.Testimonies[i])) yield break;
            }
            var filter = Spot(Q.Read) as ArchiveReading;
            yield return Use(filter);
            if (blocked) yield break;
            yield return WaitFor(() => director.ActiveInspection == filter && director.IsCameraSafe, 5);
            if (!Check(director.ActiveInspection == filter, "El mandato original y su filtro se abren en INS")) yield break;
            yield return Wait(1.4f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => director.CanInspect, 5);
            if (!Check(Q.Has(Q.Read) && filter.WasRead, "La lectura identifica el filtro del Conservador")) yield break;
            yield return WalkToStation("subbosque.copia_asamblea");
            if (blocked || !Check(Q.Evidence(Q.Authority) && Q.Has(Q.ReaderReady), "Copia del mandato preparada para la asamblea")) yield break;
            yield return WaitFor(() => Cutscene.AnyPlaying, 5);
            var film = FindObjectsByType<Cutscene>().FirstOrDefault(c => c.PersistentId == "subbosque/corto_copia_lector");
            if (!Check(film && film.IsPlaying, "Preparar la copia abre el corto del lector")) yield break;
            yield return WaitFor(() => film.CurrentTime >= 4.4f || !film.IsPlaying, 35);
            var prints = GameObject.Find("Impresiones del lector");
            Check(prints && prints.GetComponentsInChildren<MeshRenderer>().Length == 3 && prints.GetComponentsInChildren<LineRenderer>().Length == 3, "La copia reúne los tres signos de los atriles");
            if (skipReaderFilm) yield return Press(GamepadButton.East);
            yield return WaitFor(() => !film.IsPlaying, 45);
            Check(!film.IsPlaying && film.HasPlayed && !Motor.IsLocked && !Q.Has(HeartJourney.Distributed),
                  (skipReaderFilm ? "Omitir" : "Dejar terminar el corto") + " devuelve el mando con la decisión de la asamblea pendiente");
            if (!skipReaderFilm)
                yield return SaveRescueCheckpoint(FindAnyObjectByType<SaveSystem>(),
                    "Copia de los tres atriles tras el corto completo", "lector-tras-el-corto.json");
            yield return Route("Vuelta por el ramal al mosaico", bridge.Reverse().ToArray());
            if (blocked) yield break;
            var archive = FindAnyObjectByType<Q>();
            yield return WalkToStation("subbosque.atajo_terraza");
            yield return WaitFor(() => !archive.Crossing, 5);
            yield return Use(Spot(Q.Well));
            if (blocked) yield break;
            yield return WaitFor(() => SceneManager.GetActiveScene().name == "Valdara", 40);
            if (!Check(SceneManager.GetActiveScene().name == "Valdara", "El pozo devuelve al gato a Valdara")) yield break;
            yield return Frames(15);
            Bind();
            const string assembly = "valdara.final.assembly.0";
            yield return WaitFor(() => Ready(assembly), 6);
            if (!Check(Ready(assembly) && Q.Evidence(Q.Authority), "Presentar las pruebas a la asamblea está disponible en la plaza")) yield break;
            var plazaSave = FindAnyObjectByType<SaveSystem>();
            var plaza = Motor.transform.position;
            yield return SaveRescueCheckpoint(plazaSave, "C12.01 · regreso del lector con la copia para la asamblea", "plaza-tras-el-lector.json");
            if (blocked) yield break;
            var database = (GameDatabase)typeof(SaveSystem).GetField("database", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(plazaSave);
            if (!Check(SaveSystem.LoadFile(Path.Combine(folder, "plaza-tras-el-lector.json"), "Valdara", database), "Se carga el archivo exportado de la plaza")) yield break;
            yield return WaitFor(() => !plazaSave, 40);
            yield return Frames(15);
            Bind();
            if (!Check(SceneManager.GetActiveScene().name == "Valdara" && Vector3.Distance(Motor.transform.position, plaza) < .3f,
                       "La recarga devuelve al mismo punto junto al pozo de la plaza")) yield break;
            yield return WaitFor(() => Ready(assembly), 6);
            if (!Check(!blocked && Ready(assembly) && Q.AllSlides && Q.Has(Q.Read) && Q.Has(Q.ReaderReady)
                && Q.Evidence(Q.Authority), "Recargar conserva los tres atriles, el filtro, la copia y la asamblea disponible")) yield break;
            var station = Spot(assembly);
            yield return Travel(station.InteractionPoint, .32f, station, false);
            yield return WaitFor(() => PromptText() == station.Prompt, 2);
            Check(Same(Interactor.Current, station) && PromptText() == station.Prompt, "Acción visible al acercarse a Mora · " + station.Prompt);
        }

        IEnumerator VisitInterior()
        {
            var archive = FindAnyObjectByType<Q>();
            if (workshop)
            {
                yield return WalkWorkshop(archive);
                yield break;
            }
            if (!Check(archive && archive.PhotoHouse && Q.Has(Q.Rescued) && !Q.Has(Q.Emulsion)
                && !Q.Has(Q.Cut) && !Q.Has(Q.Photo) && !Q.Evidence(Q.Photo), "C11.03 pendiente en la calle oeste")) yield break;
            var house = archive.PhotoHouse;
            Vector3 Doorway(float x) => house.TransformPoint(x, .05f, -.85f);
            bool InRoom() => ControlsInRoom(Q.PhotoRoom);
            if (!Check(house.InverseTransformPoint(Motor.transform.position).x > 2.3f && !director.Zone,
                "Salida desde la calle en ISO")) yield break;
            yield return Photo("01-calle");
            yield return Travel(Doorway(1.95f), .09f);
            yield return Travel(Doorway(.65f), .12f);
            if (blocked) yield break;
            yield return Travel(house.TransformPoint(-.24f, .05f, .08f), .14f);
            yield return WaitFor(InRoom, 5);
            if (blocked || !Check(InRoom() && director.Target == CameraDirector.Mode.Ter
                && Mathf.Abs(house.InverseTransformPoint(Motor.transform.position).x) < 1f,
                "Entrada a pie por la puerta lateral hasta el banco en TER")) yield break;
            yield return Photo("02-banco");
            yield return InspectPhoto(Q.Emulsion, "03-emulsion");
            if (blocked || !Check(!Q.Has(Q.Cut) && !Ready(Q.Emulsion), "El acople queda libre tras observar la emulsión")) yield break;
            yield return ReloadRoom(Q.PhotoRoom, "Emulsión observada con la raíz conectada");
            if (blocked) yield break;
            house = FindAnyObjectByType<Q>().PhotoHouse;
            if (!Check(house && Q.Has(Q.Emulsion) && !Q.Has(Q.Cut) && !Q.Has(Q.Photo) && !Q.Evidence(Q.Photo)
                && Ready("subbosque.cortar_foto") && !Ready(Q.Emulsion) && !Ready(Q.Photo),
                "La carga conserva la emulsión y deja pendiente el corte")) yield break;
            yield return CheckRoomControl(Q.PhotoRoom, -house.forward, "Cargar antes del corte");
            if (blocked) yield break;
            yield return Use(Spot("subbosque.cortar_foto"));
            if (blocked || !Check(Q.Has(Q.Cut) && !Q.Has(Q.Photo), "La raíz se corta antes de fechar las capas")) yield break;
            yield return Wait(.8f);
            yield return InspectPhoto(Q.Photo, "04-capas");
            if (blocked || !Check(Q.Evidence(Q.Photo) && InRoom(), "Cotejo registrado de vuelta en TER")) yield break;
            yield return Travel(Doorway(.55f), .09f);
            yield return Travel(Doorway(1.95f), .1f);
            yield return Travel(Doorway(2.65f), .13f);
            yield return WaitFor(() => !director.Zone && director.IsCameraSafe, 5);
            Check(!blocked && !director.Zone && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe
                && Reader.IsGameplay && !Motor.IsLocked && house.InverseTransformPoint(Motor.transform.position).x > 2.3f
                && Q.Evidence(Q.Photo), "Regreso a pie a la calle en ISO con la prueba");
            yield return Photo("05-regreso");
        }

        IEnumerator WalkWorkshop(Q archive, bool fromGallery = false)
        {
            if (!Check(archive && archive.Workshop && Q.Has(Q.Order) && Q.Evidence(Q.Order)
                && !Q.Has(Q.Tool) && !Q.Has(Q.Nara) && !Q.Evidence(Q.Nara)
                && !director.Zone && (fromGallery || Motor.transform.position.y < 1.6f), "C11.05 pendiente en el acceso al campanario")) yield break;
            var building = archive.Workshop;
            Vector3 Passage(float z) => building.TransformPoint(-.018f, .04f, z);
            bool InWorkshop() => ControlsInRoom(Q.WorkshopRoom);
            var stairs = new[] {
                P(-10.04f, 8.62f), P(-9.54f, 9.09f), P(-8.66f, 9.60f), P(-7.64f, 10.03f),
                P(-6.69f, 10.21f), P(-5.78f, 10.08f), P(-4.87f, 10.19f), P(-3.72f, 10.59f),
                P(-3.12f, 11.53f), P(-3.07f, 12.26f)
            };
            yield return Photo("01-calle");
            yield return Route("Subida al campanario", fromGallery ? stairs.Skip(4).ToArray() : stairs);
            if (blocked || !Check(Mathf.Abs(Motor.transform.position.y - 3.6f) < .2f,
                "Rellano de la espadaña a 3,60 m")) yield break;
            yield return Photo("02-rellano");
            yield return Travel(Passage(-2.08f), .09f);
            yield return Travel(Passage(-1.12f), .10f);
            yield return Travel(Passage(-.22f), .11f);
            yield return WaitFor(InWorkshop, 5);
            if (blocked || !Check(InWorkshop() && building.InverseTransformPoint(Motor.transform.position).z > -.5f
                && !Ready("subbosque.oir_registro"), "Entrada bajo el arco hasta la mordaza en TER")) yield break;
            yield return Photo("03-mordaza");
            var clamp = Spot("subbosque.reparar_mordaza");
            yield return Use(clamp);
            if (blocked) yield break;
            yield return HoldState(new GamepadState().WithButton(GamepadButton.South), clamp.HoldSeconds + .2f);
            yield return Wait(.18f);
            if (blocked || !Check(Q.Has(Q.Tool) && !Q.Has(Q.Nara) && Ready("subbosque.oir_registro")
                && !Ready("subbosque.reparar_mordaza"), "La reparación habilita el registro sin reproducirlo")) yield break;
            yield return ReloadRoom(Q.WorkshopRoom, "Mordaza reparada antes del registro");
            if (blocked) yield break;
            building = FindAnyObjectByType<Q>().Workshop;
            if (!Check(building && Q.Has(Q.Tool) && !Q.Has(Q.Nara) && !Q.Evidence(Q.Nara)
                && !Ready("subbosque.reparar_mordaza") && Ready("subbosque.oir_registro"),
                "La carga conserva la mordaza y deja pendiente el registro")) yield break;
            yield return CheckRoomControl(Q.WorkshopRoom, -building.forward, "Cargar antes del registro");
            if (blocked) yield break;
            yield return Photo("04-reparada");
            yield return Use(Spot("subbosque.oir_registro"));
            if (blocked || !Check(talk.IsRunning, "Registro protegido abierto desde el banco")) yield break;
            yield return Photo("05-registro");
            yield return Lines();
            yield return WaitFor(() => Q.Evidence(Q.Nara) && Reader.IsGameplay && InWorkshop(), 6);
            if (!Check(Q.Evidence(Q.Nara) && Q.Has(Q.Nara) && InWorkshop() && spoken.Contains("No te pertenecen.")
                && spoken.Any(line => line.Contains("la red comunitaria los sostiene ahora")),
                "Nara, el Conservador y la razón del fallo constan en el registro")) yield break;
            yield return CheckRoomControl(Q.WorkshopRoom, -building.forward, "Cerrar el registro de Nara");
            if (blocked) yield break;
            yield return Travel(Passage(-1.12f), .10f);
            yield return Travel(Passage(-2.08f), .10f);
            yield return Route("Descenso por el campanario", stairs.Reverse().ToArray());
            yield return WaitFor(() => !director.Zone && director.IsCameraSafe, 5);
            Check(!blocked && !director.Zone && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe
                && Reader.IsGameplay && !Motor.IsLocked && Motor.transform.position.y < 1.7f && Q.Evidence(Q.Nara),
                "Regreso a pie a la calle en ISO con el registro");
            yield return Photo("06-regreso");
        }

        IEnumerator SaveStreetAndVisit(Q archive)
        {
            // El recorrido de preparación sitúa al gato delante de la puerta. Desde la calle,
            // toda la visita (incluidas las dos caras del umbral) se recorre con el mando.
            if (!Check(archive && archive.PhotoHouse && archive.Workshop, "Los dos edificios existen")) yield break;
            Vector3 feet = workshop ? new Vector3(-10.043f, 1.455f, 8.619f)
                                    : archive.PhotoHouse.TransformPoint(2.60f, .05f, -1.05f);
            Motor.Teleport(feet, Quaternion.Euler(0f, workshop ? 47f : -54.4f, 0f));
            yield return Wait(.45f);
            yield return WaitFor(() => director.CanInspect && !director.Zone && !Motor.IsLocked, 5);
            if (!Check(director.CanInspect && !director.Zone && !Motor.IsLocked &&
                       Vector3.Distance(feet, Motor.transform.position) < .4f,
                       "El punto de partida está en la calle")) yield break;
            string label = workshop ? "C11.05 · calle tras cotejar la orden" : "C11.03 · calle tras rescatar a la familia";
            var save = FindAnyObjectByType<SaveSystem>();
            int writes = save.SavesWritten;
            save.RequestSave(label);
            yield return WaitFor(() => save.SavesWritten > writes && !save.SavePending, 6);
            if (!Check(save.SavesWritten > writes && !save.SavePending && save.LastLabel == label,
                       "SaveSystem escribió la partida de calle tras jugar los requisitos")) yield break;
            string path = Path.Combine(folder, workshop ? "calle-taller.json" : "calle-fotografia.json");
            File.Copy(save.FilePath, path, true);
            var database = (GameDatabase)typeof(SaveSystem).GetField("database", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(save);
            if (!Check(SaveSystem.LoadFile(path, "Subbosque", database), "Se carga el archivo de calle del recorrido")) yield break;
            yield return Frames(15);
            Bind();
            yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked, 6);
            yield return VisitInterior();
        }

        protected override IEnumerator Checks()
        {
            Bind();
            if (interiorSave != null)
            {
                yield return WalkInterior();
                yield break;
            }
            yield return Campaign();
        }

        IEnumerator TryShelterThreshold(ArchiveShelterFacade entrance, bool open)
        {
            Vector3 outward = entrance.transform.forward;
            if (Vector3.Dot(entrance.Threshold - entrance.transform.position, outward) < 0)
                outward = -outward;
            var frontOfBoards = entrance.Threshold - outward * .30f;
            yield return Travel(frontOfBoards + outward * .85f, .12f);
            if (blocked) yield break;
            yield return Hold(StickFor(-outward), .85f);
            yield return Hold(Vector2.zero, .15f);
            float depth = Vector3.Dot(frontOfBoards - Motor.transform.position, outward);
            bool reached = open ? depth > .12f : depth > -.52f && depth < .01f;
            string action = open ? "Atravesar las hojas abiertas y pisar el zaguán" : "Las hojas cerradas detienen al gato frente a las tablas";
            if (!Check(reached, action + " · profundidad respecto a la puerta " + depth.ToString("F2") + " m"))
            {
                blocked = true;
                yield break;
            }
            yield return Travel(frontOfBoards + outward * .85f, .13f);
        }

        IEnumerator WalkRescue(Q archive)
        {
            yield return WalkToStation("subbosque.fijar_regreso");
            yield return ClosePlan();
            yield return WalkToStation("subbosque.abrir_atajo");
            yield return WalkToStation("subbosque.atajo_mercado");
            yield return WaitFor(()=>!archive.Crossing,4);
            Check(!Q.BothCrossings,"Un cruce no registra la vuelta");
            yield return WalkToStation("subbosque.atajo_terraza");
            yield return WaitFor(()=>!archive.Crossing,4);
            if(!Check(Q.BothCrossings,"El atajo conduce en ambos sentidos")) yield break;
            yield return WalkToStation("subbosque.atajo_mercado");
            yield return WaitFor(()=>!archive.Crossing,4);
            var entrance = FindAnyObjectByType<ArchiveShelterFacade>();
            if (!Check(entrance && !entrance.IsOpen, "La puerta física está cerrada al llegar")) yield break;
            yield return TryShelterThreshold(entrance, false);
            if (blocked) yield break;
            yield return WalkToStation("subbosque.reparar_entrada");
            yield return WalkToStation(ArchiveStation.FeedId);
            yield return WalkToStation("subbosque.reparar_entrada");
            yield return WaitFor(()=>!archive.OpeningShelter, 3);
            yield return Frames(3);
            if(!Check(archive.Child.gameObject.activeInHierarchy && archive.Adult.gameObject.activeInHierarchy,"Pip y Elio aparecen físicamente en el refugio"))yield break;
            yield return TryShelterThreshold(entrance, true);
            if (blocked) yield break;
            yield return WalkToStation("subbosque.voz_cuarto_contiguo");
            Check(spoken.Any(s=>s.Contains("agua de hoy")), "El subtítulo distingue una voz viva y reciente del cuarto contiguo");
            var deliveries = Spot("subbosque.leer_entregas") as ArchiveReading;
            yield return Use(deliveries);
            if (blocked) yield break;
            yield return WaitFor(() => director.ActiveInspection == deliveries && director.IsCameraSafe, 5);
            yield return Wait(1.4f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => director.CanInspect, 4);
            if (!Check(deliveries.WasRead, "Las entregas se leen y cierran con mando")) yield break;
            yield return WalkToStation("subbosque.vivencia_pip_elio");
            if (!Check(Q.Has(Q.NewWitness), "Pip cuenta su vivencia")) yield break;
            yield return WalkToStation("subbosque.cinta_salida");
            var supports = archive.EscortSupports;
            for (int i = 1; i < supports.Length; i++)
            {
                if (i == 4)
                {
                    yield return WalkToStation("subbosque.esperar_familia");
                    if (!Check(archive.Waiting && Notebook.Objective.Contains("Habla con Elio"), "Al esperar, el cuaderno indica · " + Notebook.Objective)) yield break;
                    yield return WalkToStation("subbosque.esperar_familia");
                    yield return WalkToStation("subbosque.atajo_terraza");
                    yield return WaitFor(() => !archive.Crossing, 4);
                }
                else
                    yield return Travel(supports[i].position, .43f);
                if (blocked) yield break;
                yield return WaitFor(() => archive.EscortStep >= i, 8);
                if (!Check(archive.EscortStep >= i, "Pip y Elio alcanzaron con el jugador el apoyo " + i)) yield break;
            }
            if (!Check(Notebook.Objective.Contains("devolverle la cinta") && Notebook.Objective.Contains("anudarla"), "Junto al pozo, el cuaderno indica · " + Notebook.Objective)) yield break;
            var save = FindAnyObjectByType<SaveSystem>();
            yield return SaveRescueCheckpoint(save, "C11.02 · elección de la cinta junto al pozo", "poste-antes-de-elegir.json");
            if (blocked) yield break;
            yield return Use(Spot("subbosque.anudar_cinta"));
            yield return Frames(3);
            if (!Check(Q.Has(Q.Rescued) && Q.Has(Q.RibbonTied) && !archive.Child.gameObject.activeSelf,
                       "La familia sale hacia Valdara con la cinta anudada al poste")) yield break;
            yield return SaveRescueCheckpoint(save, "C11.02 · cinta anudada en el poste del pozo", "poste-del-pozo.json");
            if (blocked) yield break;
            string postSave = Path.Combine(folder, "poste-del-pozo.json");
            var database = (GameDatabase)typeof(SaveSystem).GetField("database", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(save);
            var post = Motor.transform.position;
            if (!Check(SaveSystem.LoadFile(postSave, "Subbosque", database), "Se carga el guardado del poste")) yield break;
            yield return WaitFor(() => !save, 40);
            yield return Frames(15);
            Bind();
            archive = FindAnyObjectByType<Q>();
            if (!Check(archive && Q.Has(Q.Rescued) && Q.Has(Q.RibbonTied) && Vector3.Distance(post, Motor.transform.position) < .25f,
                       "La recarga conserva al gato en el poste y la cinta anudada")) yield break;
            yield return WalkFromPost(archive);
        }

        IEnumerator WalkFromPost(Q archive)
        {
            yield return WalkToStation("subbosque.atajo_mercado");
            yield return WaitFor(() => !archive.Crossing, 4);
            if (blocked) yield break;
            yield return Route("Puente de los estandartes",
                P(-0.57f, 1.50f), P(-1.88f, 3.71f), P(-3.72f, 5.93f),
                P(-5.61f, 8.22f), P(-7.94f, 8.69f), P(-10.02f, 6.97f));
            if (blocked) yield break;
            var doorway = archive.PhotoHouse.TransformPoint(2.60f, .05f, -1.05f);
            // El extremo del pretil queda entre el puente y el zaguán. Busca un
            // paso de la anchura del gato que tenga baldosa a la altura de la calle.
            var path = Detour(doorway, .25f, requireFloor: true);
            foreach (var footstep in path)
            {
                yield return Travel(footstep, .14f, mandatory: false);
                if (Flat(footstep - Motor.transform.position).magnitude > .45f)
                {
                    Log("Paso de la calle sin alcanzar · " + footstep + " · " +
                        string.Join(", ", Physics.OverlapSphere(footstep + Vector3.up * .48f, .43f, ~0,
                            QueryTriggerInteraction.Ignore).Select(hit => hit.name).Distinct()));
                    break;
                }
            }
            yield return Travel(doorway, .30f);
            if (blocked) yield break;
            if (!Check(Vector3.Distance(Motor.transform.position, doorway) < .65f && !director.Zone,
                       "Desde el poste, el gato llega a la puerta de la fotografía en la calle oeste")) yield break;
            yield return SaveRescueCheckpoint(FindAnyObjectByType<SaveSystem>(), "C11.03 · puerta de la fotografía desde el poste", "calle-fotografia.json");
            if (blocked) yield break;
            yield return WalkPhotoToWorkshop();
        }

        IEnumerator WalkPhotoToWorkshop()
        {
            yield return VisitInterior();
            if (blocked || !Check(Q.Evidence(Q.Photo) && !director.Zone, "El cotejo abre el recorrido hacia las placas")) yield break;
            yield return Route("Calle oeste al archivo de las órdenes",
                P(-10.04f, 8.62f), P(-9.54f, 9.09f), P(-8.66f, 9.60f), P(-7.64f, 10.03f), P(-6.69f, 10.21f));
            if (blocked) yield break;
            // La barandilla separa las inscripciones de la calle inferior. Los
            // cuatro rellanos son puntos de lectura alcanzados a pie en la escalera.
            foreach (var (id, landing) in new[] {
                (Q.Evacuation, P(-7.96f, 9.43f)), (Q.Repair, P(-7.41f, 9.67f)),
                (Q.Goodbye, P(-6.28f, 10.01f)), (Q.Order, P(-5.47f, 11.24f)) })
            {
                var reading = Spot(id) as ArchiveReading;
                if (!Check(reading && Ready(id), "Inscripción disponible · " + id)) yield break;
                yield return Travel(landing, .14f);
                if (blocked) yield break;
                if (!Same(Interactor.Current, reading))
                    yield return Hold(StickFor(Flat(reading.InteractionPoint - Motor.transform.position)), .06f);
                yield return Use(reading);
                if (blocked) yield break;
                yield return WaitFor(() => director.ActiveInspection == reading && director.IsCameraSafe, 5);
                if (!Check(director.ActiveInspection == reading, "Inspección de campo · " + id)) yield break;
                yield return Wait(1.4f);
                yield return Press(GamepadButton.East);
                yield return WaitFor(() => director.CanInspect, 4);
                if (!Check(Q.Has(id) && reading.WasRead, "Inscripción leída con el mando · " + id)) yield break;
            }
            if (!Check(Q.Evidence(Q.Order), "La orden cotejada queda en el cuaderno")) yield break;
            yield return WalkWorkshop(FindAnyObjectByType<Q>(), true);
            if (blocked || !Q.Evidence(Q.Nara) || director.Zone) yield break;
            yield return SaveRescueCheckpoint(FindAnyObjectByType<SaveSystem>(), "C11.05 · regreso del campanario con el registro", "calle-tras-el-taller.json");
        }

        IEnumerator SaveRescueCheckpoint(SaveSystem save, string label, string fileName)
        {
            int writes = save.SavesWritten;
            save.RequestSave(label);
            yield return WaitFor(() => save.SavesWritten > writes && !save.SavePending, 6);
            if (!Check(save.SavesWritten > writes && save.LastLabel == label, "Partida guardada · " + label))
            {
                blocked = true;
                yield break;
            }
            File.Copy(save.FilePath, Path.Combine(folder, fileName), true);
        }

        IEnumerator Campaign()
        {
            if(SceneManager.GetActiveScene().name=="Subbosque" && !Q.Has(Q.Started))
            {
                yield return Frames(3);
                Check(Path.GetFileName(FindAnyObjectByType<SaveSystem>().FilePath)=="subbosque_guardado.json","Abrir la región directamente usa un guardado local");
                Check(!Ready(Q.Well) && !Ready("subbosque.fijar_regreso"),"La muestra permanece aislada de la campaña");
                Check(FindObjectsByType<Examinable>().Count(p=>p.enabled)>=10,"Los diez indicios originales siguen disponibles");
                yield break;
            }
            var archive=FindAnyObjectByType<Q>();
            if(!Check(SceneManager.GetActiveScene().name=="Subbosque" && archive && Q.Has(Q.Started),"Partida activa que llegó al Subbosque")) yield break;
            yield return Frames(3);
            if(!Check(Ready(Q.Well) && !Ready("subbosque.reparar_entrada"),"Puede regresar sin abrir el atajo ni el refugio")) yield break;
            if (rescueOnly)
            {
                yield return WalkRescue(archive);
                yield break;
            }
            yield return Act("subbosque.fijar_regreso");
            yield return ClosePlan();
            yield return Act("subbosque.abrir_atajo");
            yield return Act("subbosque.atajo_mercado");
            yield return WaitFor(()=>!archive.Crossing,4);
            Check(!Q.BothCrossings,"Un cruce no registra la vuelta");
            yield return Act("subbosque.atajo_terraza");
            yield return WaitFor(()=>!archive.Crossing,4);
            if(!Check(Q.BothCrossings,"El atajo conduce en ambos sentidos")) yield break;
            yield return Act("subbosque.reparar_entrada");
            yield return Act(ArchiveStation.FeedId);
            yield return Act("subbosque.reparar_entrada");
            yield return WaitFor(()=>!archive.OpeningShelter, 3);
            yield return Frames(3);
            if(!Check(archive.Child.gameObject.activeInHierarchy && archive.Adult.gameObject.activeInHierarchy,"Pip y Elio aparecen físicamente en el refugio"))yield break;
            yield return Act("subbosque.voz_cuarto_contiguo");
            Check(spoken.Any(s=>s.Contains("agua de hoy")), "El subtítulo distingue una voz viva y reciente del cuarto contiguo");
            yield return Read("subbosque.leer_entregas");
            Check(!Ready("subbosque.cinta_salida"),"Las entregas no sustituyen el relato de la familia");
            yield return Act("subbosque.vivencia_pip_elio");
            Check(spoken.Any(s=>s.Contains("ya no habría nadie buscándonos")) && Q.Has(Q.NewWitness),"Pip conserva su línea del reencuentro");
            yield return Act("subbosque.cinta_salida");
            yield return Act("subbosque.esperar_familia");
            if (!surrender)
            {
                yield return Reload("Subbosque · la familia espera en la galería");
                archive=FindAnyObjectByType<Q>();
                if (!Check(archive.Waiting && archive.EscortStep == 0 && Q.Has(Q.Ribbon), "Cargar conserva el punto seguro y la espera de la familia")) yield break;
            }
            var supports=archive.EscortSupports;
            Vector3 initial=archive.Child.position;
            Motor.Teleport(supports[1].position,supports[1].rotation);
            yield return Wait(.6f);
            Check(archive.Waiting && Vector3.Distance(initial,archive.Child.position)<.06f,"La espera conserva a la familia en su apoyo");
            Motor.Teleport(supports[0].position,supports[0].rotation);
            yield return Act("subbosque.esperar_familia");
            for(int i=1;i<supports.Length;i++)
            {
                if(blocked) yield break;
                if(i==4)
                {
                    yield return Act("subbosque.atajo_terraza");
                    yield return WaitFor(()=>!archive.Crossing,4);
                }
                else
                {
                    yield return Travel(supports[i].position,.43f);
                    yield return WaitFor(()=>archive.EscortStep>=i,8);
                }
                if(!Check(archive.EscortStep>=i,"Pip y Elio alcanzaron con el jugador el apoyo "+i)) yield break;
                if(i==1)
                {
                    Motor.Teleport(supports[supports.Length-1].position,supports[0].rotation);
                    Vector3 last=archive.Child.position;
                    yield return Wait(.5f);
                    Check(Vector3.Distance(last,archive.Child.position)<.06f && !Q.Has(Q.Rescued),"El grupo espera si el jugador abandona el camino");
                    Motor.Teleport(supports[1].position,supports[1].rotation);
                }
            }
            var ribbonChoice = Spot(surrender ? "subbosque.devolver_cinta" : "subbosque.anudar_cinta");
            yield return Use(ribbonChoice);
            yield return Frames(3);
            if(!Check(Q.Has(Q.Rescued) && Q.Has(surrender?Q.RibbonGiven:Q.RibbonTied) && !archive.Child.gameObject.activeSelf,
                      "La familia sale hacia Valdara; la cinta queda en el destino elegido"))yield break;
            if (interiorSave != null && !workshop)
            {
                yield return SaveStreetAndVisit(archive);
                yield break;
            }
            yield return Read(Q.Emulsion);
            yield return Act("subbosque.cortar_foto");
            yield return Read(Q.Photo);
            yield return Read(Q.Goodbye);
            yield return Read(Q.Evacuation);
            Check(!Ready(Q.Order),"Dos de los tres relieves aún no permiten cotejar la orden");
            yield return Read(Q.Repair);
            yield return Read(Q.Order);
            if (blocked) yield break;
            if (interiorSave != null && workshop)
            {
                yield return SaveStreetAndVisit(archive);
                yield break;
            }
            yield return Act("subbosque.reparar_mordaza");
            yield return Act("subbosque.oir_registro");
            Check(Q.Evidence(Q.Nara) && spoken.Any(s=>s=="No te pertenecen."),"La herramienta conserva la fuente de Nara y su objeción literal");
            foreach(string id in Q.Testimonies.Reverse()) yield return Act("subbosque.colocar_"+id);
            yield return Read(Q.Read);
            yield return Act("subbosque.copia_asamblea");
            Check(Q.Has(Q.Authority) && Q.Evidence(Q.Authority) && !Q.Has("corazon_partida_acordada"),"El lector abre la asamblea, la partida al Corazón espera su consentimiento");
            var save=FindAnyObjectByType<SaveSystem>();
            save.RequestSave("Subbosque · familia y comparaciones");
            yield return WaitFor(()=>!save.SavePending && File.Exists(save.FilePath),4);
            if(File.Exists(save.FilePath))File.Copy(save.FilePath,Path.Combine(folder,"subbosque-completo.json"),true);
            yield return Act(Q.Well);
            yield return WaitFor(()=>SceneManager.GetActiveScene().name=="Valdara",15);
            if(!Check(SceneManager.GetActiveScene().name=="Valdara","El pozo desemboca en Valdara")) yield break;
            Bind();
            yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe,5);
            var well=Spot(Q.HomeGate);
            Check(well && (well.InteractionPoint-Motor.transform.position).magnitude<3f,"El regreso termina junto al extremo real del pozo");
            var family=Spot("subbosque.familia_en_valdara");
            if(!Check(family && Ready("subbosque.subir_altillo"),"Pip y Elio ocupan el dormitorio del refugio tras el rescate"))yield break;
            yield return Act("subbosque.subir_altillo");
            yield return WaitFor(()=>!Motor.IsLocked,4);
            Check((Motor.transform.position-family.InteractionPoint).magnitude<4,"Los peldaños conducen al altillo amueblado");
            yield return Act("subbosque.familia_en_valdara");
            Check(spoken.Any(s=>s.Contains("provisional")) && Q.Has("subbosque.familia_alojada"),"Elio explica el alojamiento hasta poder reparar su casa");
            yield return Act("subbosque.bajar_altillo");
            yield return WaitFor(()=>!Motor.IsLocked,4);
            var hut=GameObject.Find("Mundo/Cabaña de Brumo");
            Check(hut && hut.transform.Find("Cama").gameObject.activeInHierarchy && (hut.transform.position-Motor.transform.position).magnitude<3,"Al volver, la cama del gato continúa accesible");
            Check(!Ready("subbosque.testigo_mora"), "Mora aún no ha recuperado toda la escena del solar");
            yield return Act("subbosque.testigo_brumo");
            yield return Act("subbosque.testigo_mora");
            Check(Q.Has(Q.BrumoRecall) && Q.Has(Q.MoraRecall), "Brumo y Mora recuperaron sus recuerdos en dos conversaciones situadas");
            save=FindAnyObjectByType<SaveSystem>();save.RequestSave("Regreso del Subbosque · asamblea pendiente");
            yield return WaitFor(()=>!save.SavePending && File.Exists(save.FilePath),4);
            if(File.Exists(save.FilePath))File.Copy(save.FilePath,Path.Combine(folder,"comunidades.json"),true);
        }
    }
}
#endif
