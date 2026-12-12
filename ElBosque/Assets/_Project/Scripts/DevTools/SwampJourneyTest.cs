#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine.UIElements;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.InputSystem.LowLevel;
using Q = ElBosque.Mission.SwampInvestigation;

namespace ElBosque.DevTools
{
    /// <summary>C06 desde el taller. Acciones de escena situadas, dos viajes reales y prueba separada de la ventana de
    /// daño.</summary>
    public sealed class SwampJourneyTest : RecorridoConMandoTest
    {
        static string output;
        static bool changeFirst, contactsOnly, walkCampaign;
        static bool continuing, laboratoryOnly, eiraOnly, stayAtStation;
        protected override string Title => eiraOnly ? "M-Mora · la estación desplazada" : laboratoryOnly ? "Pantano · la sala del laboratorio" : "Pantano · del taller a la voz de Eira";
        protected override string OutputFolder => output;
        public static void Run(string folder, bool withChange = false, bool campaignLoaded=false)
        {
            contactsOnly=walkCampaign=false;
            output = folder;
            laboratoryOnly = eiraOnly = false;
            changeFirst = withChange; continuing=campaignLoaded;
            Directory.CreateDirectory(folder);
            Launch<SwampJourneyTest>();
        }
        /// <summary>Solo en una muestra recién abierta, con el guardado aislado por el arnés de Play.</summary>
        public static void RunLaboratory(string folder)
        {
            contactsOnly=walkCampaign=false;
            output = folder;
            eiraOnly = false;
            laboratoryOnly = true;
            changeFirst = continuing = false;
            Directory.CreateDirectory(folder);
            Launch<SwampJourneyTest>();
        }

        // Partida aislada en Valdara después de escuchar la bobina con Mora, con o sin pacto.
        public static void RunEira(string folder, bool leaveJunco)
        {
            contactsOnly=walkCampaign=false;
            output = folder;
            eiraOnly = true;
            laboratoryOnly = continuing = changeFirst = false;
            stayAtStation = leaveJunco;
            Directory.CreateDirectory(folder);
            Launch<SwampJourneyTest>();
        }

        public static void RunContacts(string folder)
        {
            output=folder;
            eiraOnly=laboratoryOnly=continuing=changeFirst=false;
            walkCampaign=false; contactsOnly=true;
            Directory.CreateDirectory(folder);
            Launch<SwampJourneyTest>();
        }

        IEnumerator SlideContact(int n,bool testSlip=false)
        {
            string key=Q.Contact+(n-1);
            bool disconnect=Q.Has(key+".puesto");
            var point=Spot("pantano.antesala.contacto_"+n);
            yield return Use(point, !disconnect);if(blocked)yield break;
            if(disconnect)
            {
                if(!Check(!Q.Has(key+".puesto") && Q.Has(key),"Separar conserva el fragmento "+n))blocked=true;
                yield break;
            }
            Vector2 direction=n==1?Vector2.left:n==2?Vector2.up:Vector2.right;
            if(testSlip)
            {
                yield return HoldState(new GamepadState{leftStick=-direction}.WithButton(GamepadButton.South),.55f);
                if(!Check(!Q.Has(key) && !Motor.IsLocked,"El carril equivocado no graba y permite soltar")){blocked=true;yield break;}
                yield return Use(point,true);if(blocked)yield break;
            }
            yield return HoldState(new GamepadState{leftStick=direction}.WithButton(GamepadButton.South),.65f);
            if(!Check(Q.Has(key+".puesto") && Q.Has(key),"La lengüeta llega físicamente al asiento "+n))blocked=true;
        }

        IEnumerator TestReader()
        {
            if(!Check(Q.Voices && !Q.Has(Q.Recording),"La grabación está pendiente después de la caseta"))yield break;
            if(!Q.Has(Q.Spare)){yield return Use(Spot("pantano.antesala.bobina"));if(blocked)yield break;}
            if(!Q.Has(Q.Mounted)){yield return Use(Spot("pantano.antesala.lector"));if(blocked)yield break;}
            yield return SlideContact(3,true);if(blocked)yield break;
            yield return SlideContact(1);if(blocked)yield break;
            yield return SlideContact(3);if(blocked)yield break;
            var saved=FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(()=>!saved.SavePending && saved.LastLabel=="Contacto separado del lector",4);
            if(!Check(saved.HasSave && saved.LastLabel=="Contacto separado del lector",
                "Soltar después de separar guarda el estado real del lector"))yield break;
            yield return Use(Spot("pantano.antesala.auricular"));if(blocked)yield break;
            yield return Reload("Lector con dos fragmentos y un contacto separado");if(blocked)yield break;
            if(!Check(Q.Has(Q.Contact+"2") && !Q.Has(Q.Contact+"2.puesto") && !Q.Has(Q.Recording),
                "La recarga conserva el fragmento y la separación"))yield break;
            yield return SlideContact(2);if(blocked)yield break;
            Check(Q.Has(Q.Recording) && !Q.Has(Q.Detector),"Tres fragmentos recuperados antes del detector");
        }

        IEnumerator EiraJourney()
        {
            if (!Check(SceneManager.GetActiveScene().name == "Valdara" && Q.Has(Q.Recording) && Q.Has(Q.MoraHeard)
                && !Q.Has(EiraExpedition.Anchor), "Guardado anterior a la salida; Mora ya reconoció la grabación")) yield break;
            if (!Q.Has(EiraExpedition.Trail)) yield return Take("valdara.pantano.mora");
            if (stayAtStation)
            {
                var sheet = Spot(EiraTrailReading.Id) as EiraTrailReading;
                if (!Check(sheet && Ready(EiraTrailReading.Id), "El dibujo y la ficha están sobre la mesa")) yield break;
                var count = Notebook.Entries.Count();
                Motor.Teleport(sheet.ActorPosition, Quaternion.LookRotation(Flat(sheet.InteractionPoint - sheet.ActorPosition)));
                yield return Frames(4);
                yield return Use(sheet);
                yield return WaitFor(() => director.ActiveInspection == sheet, 4);
                if (!Check(director.ActiveInspection == sheet, "El botón abre la ficha sobre la mesa del fonógrafo")) yield break;
                var hud = FindAnyObjectByType<HudView>().Root;
                var ink = Resources.Load<Texture2D>("FichaDeGuardiaEira");
                yield return WaitFor(() => hud.Q<Image>("laminaDeEira")?.worldBound.width > 0f, 2);
                var page = hud.Q<Image>("laminaDeEira");
                if (!Check(ink && page != null && page.image == ink && page.scaleMode == ScaleMode.ScaleToFit &&
                           page.worldBound.height > 0f, "El lector muestra la ilustración completa de la ficha")) yield break;
                yield return Press(GamepadButton.East);
                yield return WaitFor(() => !director.ActiveInspection && Reader.IsGameplay, 5);
                if (!Check(!director.ActiveInspection && Reader.IsGameplay && hud.Q<Image>("laminaDeEira") == null &&
                           Notebook.Entries.Count() == count && !Q.Has(EiraExpedition.Anchor),
                           "B devuelve el control sin consumir pruebas ni resolver el ancla")) yield break;
            }
            yield return TravelTo(Q.TimoMap, "PantanoOlvido");
            if (blocked) yield break;
            const string prefix = "pantano.eira.";
            if (!Check(Ready(prefix+"anchor") && !Ready(prefix+"refuge") && !Ready(prefix+"offer"),
                "El refugio y la decisión esperan al ancla y los testimonios")) yield break;
            IEnumerator Act(string id, bool situar = true)
            {
                var spot = Spot(prefix+id);
                if (!spot) { Stop("Falta " + id); yield break; }
                // Aproximación situada sobre el punto de tablas de cada tramo; foco y botón de juego reales.
                if (situar)
                {
                    Vector3 feet = spot.transform.position - Vector3.forward * .55f;
                    Motor.Teleport(feet,Quaternion.LookRotation(Flat(spot.InteractionPoint-feet)));
                }
                yield return Frames(3);
                for (int attempt = 0; attempt < 3 && !blocked; attempt++)
                {
                    bool done = false;
                    void Observe(IInteractable chosen) { if (Same(chosen,spot)) done = true; }
                    Interactor.Interacted += Observe;
                    yield return Use(spot);
                    Interactor.Interacted -= Observe;
                    if (done) yield break;
                    Log("Reenfocar tras el movimiento · " + id + " · " + Describe(Interactor.Current));
                    yield return Wait(.3f);
                }
                if (!blocked) Stop("El botón no ejecutó " + id);
            }
            var walk = FindAnyObjectByType<Q>().CompanionWalk;
            for (int i = 0; i <= 6 && !blocked; i++) yield return Travel(walk[i].position, .65f);
            yield return Act("anchor", false);
            if (blocked) yield break;
            for (int i = 7; i <= 8 && !blocked; i++) yield return Travel(walk[i].position, .65f);
            yield return Act("junco", false);
            if (blocked) yield break;
            if (!Check(Q.Has(EiraExpedition.Encounter), "Junco explicó dónde vive Eira")) yield break;
            var meander = Meander();
            Motor.Teleport(meander[2] + Vector3.up * .09f, Quaternion.LookRotation(Flat(meander[1]-meander[2])));
            yield return Frames(4);
            yield return Travel(meander[1], .32f);
            yield return Act("roll", false);
            if (blocked || !Check(Q.Has(EiraExpedition.Register), "La ficha del libro quedó registrada")) yield break;
            yield return Reload("Registro de la sanadora leído");
            if (blocked || !Check(Ready(prefix+"refuge") && !Ready(prefix+"offer"), "La carga conserva la ficha y las dos personas")) yield break;
            yield return Travel(meander[0], .34f);
            yield return Act("refuge", false);
            if (blocked || !Check(Q.Has(EiraExpedition.Rescued) && !Q.Has(EiraExpedition.Return), "El rescate no decide por Junco")) yield break;
            yield return Travel(meander[1], .3f);
            yield return Act("back", false);
            yield return Act("junco");
            yield return Act(stayAtStation ? "stay" : "offer");
            if (blocked) yield break;
            yield return Reload("Retorno de las dos hermanas");
            Check(Q.Has(EiraExpedition.Return) && Q.Has(EiraExpedition.Rescued) &&
                  Q.Has(EiraExpedition.Staying) == stayAtStation && Q.Has(EiraExpedition.Accepted) != stayAtStation
                  && !Ready(prefix+"offer") && !Ready(prefix+"stay"), "Una decisión persistente, sin fuente alternativa para la otra rama");
            yield return TravelTo(Q.Pier, "Valdara");
            if (blocked) yield break;
            var well = Spot(EiraWellReunion.Well);
            if (!Check(well && Ready(EiraWellReunion.Well) && EiraWellReunion.Awaiting, "Eira y Mora esperan junto al pozo")) yield break;
            Motor.Teleport(well.transform.position - Vector3.forward * .8f, Quaternion.identity);
            yield return Frames(3);
            yield return Use(well);
            if (blocked) yield break;
            var film = well.GetComponent<Cutscene>();
            if (!Check(film && film.IsPlaying, "La acción del pozo inicia el plano de las hermanas")) yield break;
            yield return WaitFor(() => film.CurrentTime >= 1.1f, 4);
            foreach (string subject in stayAtStation ? new[] { "Mora con el mapa", "Eira", "Mapa desplegado en el brocal" }
                    : new[] { "Mora con el mapa", "Eira", "Junco", "Mapa desplegado en el brocal" })
            {
                var figure = well.transform.Find(subject);
                if (!Check(figure && figure.gameObject.activeInHierarchy, "Presencia en plano · " + subject)) continue;
                var head = figure.GetComponentsInChildren<Transform>().FirstOrDefault(bone => bone.name == "Head");
                Vector3 upper = View.WorldToViewportPoint(head ? head.position : figure.position);
                Vector3 lower = View.WorldToViewportPoint(figure.position);
                bool Inside(Vector3 point) => point.z > 0 && point.x > .02f && point.x < .98f && point.y > .03f && point.y < .97f;
                Check(Inside(upper) && Inside(lower), $"Encuadre de {subject} · cabeza/centro {upper:F2}, apoyo {lower:F2}");
            }
            if (stayAtStation) yield return Press(GamepadButton.East);
            yield return WaitFor(() => Q.Has(EiraExpedition.Chart) && !Motor.IsLocked, 32);
            if (!Check(Q.Has(EiraExpedition.Chart) && !EiraWellReunion.Awaiting,
                       stayAtStation ? "Omitir entrega la ruta dibujada por Eira" : "La conversación completa entrega la ruta")) yield break;
            yield return Reload("El mapa de Eira y Mora junto al pozo");
            if (blocked || !Check(Q.Has(EiraExpedition.Chart) && !EiraWellReunion.Awaiting &&
                Spot(EiraWellReunion.Well).Prompt == "Consultar la ruta de Eira", "La carga conserva el canal y la reunión terminada")) yield break;
            yield return TravelTo(Q.TimoMap, "PantanoOlvido");
            if (blocked) yield break;
            var swamp = FindAnyObjectByType<Q>();
            yield return Act("dock");
            Check(Vector3.Distance(Motor.transform.position,swamp.CompanionWalk[6].position) < .9f,
                "La corriente deja al gato en las tablas de la estación");
            yield return Act("anchor");
            Check(Vector3.Distance(Motor.transform.position,swamp.CompanionWalk[0].position) < .9f,
                "La ruta inversa devuelve al embarcadero con la decisión de Junco intacta");
        }

        // Eje medido en Art/PantanoOlvido/referencia/trazado.json, del Coro al rellano.
        static Vector3[] Meander() => new[] {
            P(-3.19f,17.57f), P(-2.08f,17.14f), P(-.75f,16.46f), P(.13f,15.54f),
            P(.52f,13.99f), P(.40f,12.10f), P(-.09f,10.81f), P(-.12f,9.85f), P(.74f,8.33f),
            P(1.82f,7.42f), P(2.57f,6.52f), P(3.49f,7.14f), P(4.54f,7.42f),
            P(6.24f,8.81f), P(6.70f,9.03f), P(6.90f,9.40f) };

        IEnumerator LaboratorySample()
        {
            if (!Check(SceneManager.GetActiveScene().name=="PantanoOlvido" &&
                       !new[]{Q.Assignment,Q.Started,Q.Recording,Q.Off,Q.Master,Q.Memory,Q.LaboratoryDial}.Any(Q.Has),
                       "Muestra del Pantano sin campaña cargada")) yield break;
            // Única preparación situada. Todavía hay presión, el control de descarga no se ha usado
            // y el jugador está DELANTE de la puerta cerrada. El guardado lo gestiona el arnés.
            foreach (var flag in new[]{"nara_rutas_leidas",Q.Assignment,Q.Lamp,Q.Rations,Q.Route,Q.Started,
                                      Q.TimoVoice,Q.Echo,Q.Spare,Q.Mounted,Q.Recording})
                GameState.SetFlag(flag);
            for (int i=0; i<3; i++)
            {
                GameState.SetFlag(Q.Contact+i);
                GameState.SetFlag(Q.Pipe+i);
            }
            Motor.Teleport(new Vector3(7.56f,1.41f,10.56f),Quaternion.Euler(0,31,0));
            yield return Reload("En la escalera, con los tres conductos rotos antes de la descarga");
            if (blocked) yield break;
            var gate = Spot(Q.LaboratoryEntry);
            var needle = Spot("pantano.antesala.aguja");
            if (!Check(gate && needle && gate.Priority==needle.Priority,
                       "La aguja y la puerta se pueden elegir por orientación en la escalera")) yield break;
            if (!Check(gate && !Q.Has(Q.Off) && !Ready(Q.LaboratoryMaster) &&
                gate.GetAvailability(Interactor,out string reason)==Availability.Blocked && !string.IsNullOrEmpty(reason),
                "Romper los conductos no abre la sala ni entrega la bobina")) yield break;
            yield return WaitFor(()=>Same(Interactor.Current,gate) && Interactor.CurrentAvailability==Availability.Blocked,3);
            if (!Check(Same(Interactor.Current,gate) && Interactor.CurrentAvailability==Availability.Blocked,
                       "El picaporte indica la presión en la escalera")) yield break;
            yield return Press(GamepadButton.South);
            yield return Photo("01-umbral-cerrado");
            if (!Check(!FindAnyObjectByType<Q>().InLaboratory && !Q.Has(Q.Off) && !Q.Has(Q.Master),
                       "El botón no permite pasar a través de la puerta cerrada")) yield break;
            yield return Route("Del laboratorio a las máscaras por la pasarela",Meander().Reverse().ToArray());
            if (blocked) yield break;
            yield return Use(Spot("pantano.coro.descarga"));
            if (blocked || !Check(Q.Has(Q.Off) && !Ready(Q.LaboratoryMaster),
                                  "El mando baja la palanca sin entregar la bobina")) yield break;
            yield return WaitFor(() => Cutscene.AnyPlaying, 3);
            var film = FindObjectsByType<Cutscene>(FindObjectsInactive.Exclude)
                .FirstOrDefault(candidate => candidate.PersistentId == "pantano.corto.descarga_del_coro");
            if (!Check(film && film.IsPlaying, "El corto de la descarga comienza al bajar la palanca")) yield break;
            yield return WaitFor(() => film.CurrentTime > 1.8f, 3);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !film.IsPlaying && Reader.IsGameplay && director.IsCameraSafe, 3);
            if (!Check(!film.IsPlaying && Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked &&
                       film.HasPlayed && Ready(Q.LaboratoryEntry), "B devuelve el mando en la terraza y deja libre el umbral")) yield break;
            var saved = FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(() => saved.LastLabel == "El Coro queda en silencio", 5);
            Check(saved.HasSave && saved.LastLabel == "El Coro queda en silencio" &&
                  Notebook.Objective.Contains("abre la puerta") &&
                  ValdaraGuide.Swamp(FindAnyObjectByType<Q>()).Target == Q.LaboratoryEntry,
                  "La descarga se guarda y el objetivo señala la puerta desbloqueada");
            yield return Route("Del Coro al lector por el meandro",Meander());
            if (!blocked) yield return LaboratoryVisit(true);
        }

        bool Arrived(bool inside)
        {
            if (!Reader.IsGameplay || Motor.IsLocked || Motor.IsBusy || !director.IsCameraSafe ||
                director.OverlayFade > .01f || FindAnyObjectByType<Q>().InLaboratory != inside) return false;
            return inside ? director.Target==CameraDirector.Mode.Ter && director.Zone && director.Zone.ZoneId==Q.LaboratoryRoom
                          : director.Target==CameraDirector.Mode.Iso && !director.Zone;
        }

        bool ClearOfFacade()
        {
            var facade = FindAnyObjectByType<Q>().transform.parent.Find("Hitos y construcciones/Laboratorio_Humedal");
            if (!facade) return false;
            var offset = Motor.transform.position - facade.position;
            float depth = Vector3.Dot(offset, -facade.forward);
            // Aro (0,17 m), cápsula (0,18 m) y margen del controlador (0,02 m).
            return depth > .37f && depth < .95f && Mathf.Abs(Vector3.Dot(offset, facade.right)) < .48f;
        }

        IEnumerator WaitForLanding(bool inside)
        {
            double deadline = Time.realtimeSinceStartupAsDouble + TravelArrival.MaximumWait + 3.0;
            while (!Arrived(inside) && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
        }

        IEnumerator Door(bool inside)
        {
            yield return Use(Spot(inside ? Q.LaboratoryEntry : Q.LaboratoryExit));
            if (blocked) yield break;
            yield return WaitForLanding(inside);
            if (!inside && !Check(ClearOfFacade(), "El gato vuelve a la escalera por delante de la madera y del aro"))
            {
                blocked=true;
                yield break;
            }
            if (!Check(Arrived(inside) && Ready(inside ? Q.LaboratoryExit : Q.LaboratoryEntry),
                       inside ? "El picaporte conduce a la sala TER y devuelve el mando" :
                                "La salida devuelve el mando en ISO sobre la escalera"))
                blocked=true;
        }

        IEnumerator LaboratoryVisit(bool inspect)
        {
            yield return Travel(P(7.46f,10.37f),.22f);
            if (blocked || !Check(Q.Has(Q.Off) && !Q.Has(Q.Master) && !Ready(Q.LaboratoryMaster) &&
                Ready(Q.LaboratoryEntry),"Desde fuera solo se puede entrar, sin alcanzar la bobina")) yield break;
            yield return Door(true);
            if (blocked) yield break;
            var bench=Spot(Q.LaboratoryMaster);
            if (!Check(bench && Ready(Q.LaboratoryMaster) && Flat(bench.InteractionPoint-Motor.transform.position).magnitude>1.4f,
                       "Hay que recorrer la sala hasta el banco de la bobina")) yield break;
            Check(Notebook.Objective.Contains("banco de instrumentos") &&
                  ValdaraGuide.Swamp(FindAnyObjectByType<Q>()).Target == Q.LaboratoryMaster,
                  "En la sala, el objetivo señala el banco de instrumentos");
            yield return Photo("02-laboratorio");
            if (inspect)
            {
                yield return Door(false);
                if (blocked || !Check(!Q.Has(Q.Master) && !Ready(Q.LaboratoryMaster),
                                      "Es posible salir sin recoger la bobina")) yield break;
                yield return Reload("En el umbral exterior con la puerta abierta");
                if (blocked || !Check(Arrived(false) && ClearOfFacade() && Ready(Q.LaboratoryEntry) && !Ready(Q.LaboratoryMaster),
                                      "Cargar fuera conserva el paso abierto sin adelantar la recogida")) yield break;
                yield return Door(true);
                if (blocked) yield break;
                var dial=Spot(Q.LaboratoryDial) as InspectionPoint;
                yield return Use(dial);
                if (blocked) yield break;
                yield return WaitFor(()=>Inspecting,5);
                if (!Check(Inspecting && director.ActiveInspection==dial && !Q.Has(Q.Master),
                           "El manómetro tiene una lectura INS independiente")) yield break;
                yield return Photo("03-manometro");
                yield return Wait(1.45f);
                yield return Press(GamepadButton.East);
                yield return WaitForLanding(true);
                if (!Check(Arrived(true) && dial.WasRead && !Q.Has(Q.Master) && !Q.Has(Q.MasterStamp),
                           "Cerrar la lectura devuelve TER sin acreditar la firma de Lira")) yield break;
                yield return CheckRoomControl(Q.LaboratoryRoom, -director.Zone.transform.forward, "Cerrar el manómetro");
                if (blocked) yield break;
                yield return ReloadRoom(Q.LaboratoryRoom, "En la sala tras leer el manómetro");
                if (blocked || !Check(Arrived(true) &&
                    Q.Has(Q.LaboratoryDial) && Ready(Q.LaboratoryMaster) && !Ready(Q.LaboratoryEntry),
                    "La carga interior mantiene posición, cámara, lectura y bobina pendiente")) yield break;
                yield return CheckRoomControl(Q.LaboratoryRoom, director.Zone.transform.right, "Cargar tras leer el manómetro");
                if (blocked) yield break;
            }
            yield return Use(Spot(Q.LaboratoryMaster));
            if (blocked) yield break;
            yield return WaitFor(()=>Q.Has(Q.Master),2);
            if (!Check(Q.Has(Q.Master) && !Ready(Q.LaboratoryMaster) && !Q.Has(Q.MasterStamp) && !Q.Has(Q.Memory),
                       "El mando extrae una sola bobina dentro, sin resolver el cotejo")) yield break;
            var saved = FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(() => saved.LastLabel == "La bobina maestra del laboratorio", 5);
            Check(saved.HasSave && saved.LastLabel == "La bobina maestra del laboratorio" &&
                  Notebook.Objective.Contains("Vuelve a la pasarela") &&
                  ValdaraGuide.Swamp(FindAnyObjectByType<Q>()).Target == Q.LaboratoryExit,
                  "La recogida se guarda y el objetivo señala la salida");
            yield return ReloadRoom(Q.LaboratoryRoom, "Bobina extraída dentro del laboratorio");
            if (blocked || !Check(Arrived(true) && Q.Has(Q.Master) && !Ready(Q.LaboratoryMaster) && Ready(Q.LaboratoryExit) &&
                       !Spot(Q.LaboratoryMaster).GetComponentsInChildren<MeshFilter>().Any(m=>m.sharedMesh && m.sharedMesh.name=="Bobina_De_Registro"),
                       "Cargar en TER deja vacío el soporte y permite salir")) yield break;
            yield return Photo("04-soporte-vacio");
            yield return Door(false);
            if (blocked) yield break;
            yield return Route("Bajar al rellano del lector",P(6.90f,9.40f),P(6.70f,9.03f),P(6.24f,8.81f));
            if (blocked) yield break;
            yield return Photo("05-regreso-al-rellano");
            Check(Arrived(false) && Q.Has(Q.Off) && Q.Has(Q.Master) && !Ready(Q.LaboratoryMaster) &&
                  Motor.transform.position.y>.60f && Motor.transform.position.y<1.10f,
                  "El regreso a la pasarela conserva la bobina y la descarga");
        }

        bool Ready(string id) => Spot(id) && Spot(id).GetAvailability(Interactor, out _) == Availability.Ready;
        internal static IEnumerator TraceTheWindow(Q investigation,
            System.Func<Vector3,float,IEnumerator> walk, System.Func<bool,string,bool> check)
        {
            if (!check(investigation.TrackingLight && !Q.Has(Q.Echo),
                    "Levantar la lámpara deja pendiente localizar la raíz")) yield break;
            yield return Wait(.65f);
            if (!check(!Q.Has(Q.Echo), "Esperar junto a la ventana no distingue las dos voces")) yield break;
            yield return walk(investigation.ForkFoot, .55f);
            yield return WaitFor(() => investigation.LitKnots == 1, 4f);
            if (!check(investigation.LitKnots == 1, "La luz revela la horquilla · lámpara " + investigation.TrackingLight +
                " · Timo " + investigation.AtTheHut + " · nudos " + investigation.LitKnots +
                " · curva " + investigation.ForkFoot + " · gato " + FindAnyObjectByType<ElBosque.Player.CatMotor>().transform.position +
                " · controles " + FindAnyObjectByType<ElBosque.Player.PlayerInputReader>().Context)) yield break;
            yield return walk(investigation.DrainFoot, .55f);
            yield return WaitFor(() => investigation.HeardDrain, 3f);
            if (!check(investigation.HeardDrain && investigation.LitKnots == 1 && !Q.Has(Q.Echo), "El desagüe de un solo golpe permite probar el otro ramal")) yield break;
            yield return walk(investigation.ReturnFoot, .55f);
            yield return WaitFor(() => investigation.LitKnots == 2, 4f);
            if (!check(investigation.LitKnots == 2, "Dos pulsos conducen a la unión que vuelve al vidrio")) yield break;
            yield return walk(investigation.GlassFoot, .85f);
            yield return WaitFor(() => Q.Has(Q.Echo), 3);
            if (!check(Q.Has(Q.Echo), "La luz alcanza el vidrio al acercar el farol")) yield break;
            var input = FindAnyObjectByType<ElBosque.Player.PlayerInputReader>();
            bool FinishedFilm() => GameState.IsConsumed("pantano.corto.voz_en_el_vidrio") && !Cutscene.AnyPlaying && input.IsGameplay;
            yield return WaitFor(FinishedFilm, 12);
            check(FinishedFilm(), "El corto del eco termina y devuelve al gato a la pasarela");
        }

        // Entrada de la campaña continua: la partida debe venir de la rama Cambio.
        public static void RunCampaignWalk(string folder)
        {
            output=folder;
            laboratoryOnly=eiraOnly=contactsOnly=false;
            continuing=changeFirst=walkCampaign=true;
            Directory.CreateDirectory(folder);
            Launch<SwampJourneyTest>();
        }

        static Vector3[] WestMeander() => new[] {
            P(-5.94f,-2.64f),P(-7.48f,-1.59f),P(-9.13f,-.45f),P(-10.28f,1.03f),P(-10.68f,2.49f),
            P(-10.83f,4.07f),P(-10.38f,4.98f),P(-9.19f,5.91f),P(-8.50f,7.28f),P(-8.60f,9.70f),
            P(-8.84f,11.95f),P(-9.54f,14.15f),P(-10.26f,15.96f),P(-10.15f,16.63f),P(-9.79f,17.05f),
            P(-9,17.14f),P(-8.26f,16.97f),P(-7.71f,16.97f),P(-6.91f,19.40f),P(-6.75f,20.05f),
            P(-5.89f,21.97f),P(-4.55f,23.55f),P(-4.01f,22.16f),P(-3.62f,19.86f),P(-3.19f,17.57f) };

        static Vector3[] TreeToWorkshop() => new[] {
            P(-41.58f,38.42f),P(-42.81f,37.19f),P(-44.72f,35.28f),P(-41.5f,33.2f),
            P(-37,31.4f),P(-33.2f,30.7f),P(-30,29),P(-26.4f,27.2f),P(-22.6f,26.4f),P(-18.2f,25.1f),
            P(-14.6f,23),P(-12.6f,17.5f),P(-9.6f,12),P(-6.3f,6.6f),P(-3.8f,8.2f),P(2.8f,8.2f),
            P(6.3f,6.6f),P(10,11),P(13.4f,16.8f),P(16.8f,22),P(17.4f,23.6f) };

        IEnumerator CrossByPad(string id,string scene)
        {
            yield return Use(Spot(id));
            if(blocked)yield break;
            yield return WaitFor(()=>SceneManager.GetActiveScene().name==scene,20);
            if(SceneManager.GetActiveScene().name!=scene){Stop("El viaje por "+id+" no llegó a "+scene);yield break;}
            Bind();
            yield return WaitFor(()=>Reader.IsGameplay && !Motor.IsLocked && director.IsCameraSafe,8);
            Check(Reader.IsGameplay,"El viaje por "+id+" entrega el mando en "+scene);
        }

        IEnumerator FollowFromHere(string name,Vector3[] path,int end)
        {
            int nearest=Enumerable.Range(0,path.Length).OrderBy(i=>Flat(path[i]-Motor.transform.position).sqrMagnitude).First();
            var section=nearest<=end ? path.Skip(nearest).Take(end-nearest+1) :
                path.Skip(end).Take(nearest-end+1).Reverse();
            yield return Route(name,section.ToArray());
        }

        IEnumerator CampaignWalk()
        {
            string scene=SceneManager.GetActiveScene().name;
            if(!Check((scene=="Valdara" || scene=="PantanoOlvido") && Q.Has("nara_rutas_leidas") && Q.Has("testimonio_cambio"),
                "Campaña de Cambio con las rutas de Nara disponibles"))yield break;
            if(scene=="Valdara" && !Q.Has(Q.Master))
            {
                var path=TreeToWorkshop();
                if(Motor.transform.position.y < -10)
                {
                    yield return Use(Spot("valdara.biblioteca.salida"));
                    yield return WaitFor(()=>Motor.transform.position.y>-10 && !Motor.IsLocked,8);
                }
                yield return FollowFromHere("Del claro de Lira al taller de Timo",path,path.Length-1);
                if(blocked)yield break;
                string[] ids={"timo","provisiones","lampara","refugios"};
                string[] flags={Q.Assignment,Q.Rations,Q.Lamp,Q.Route};
                for(int i=0;i<ids.Length;i++)
                {
                    if(Q.Has(flags[i]))continue;
                    yield return Use(Spot("valdara.pantano."+ids[i]), completeHold: ids[i]=="lampara");
                    if(blocked || !Check(Q.Has(flags[i]),"Taller · "+ids[i]))yield break;
                }
                yield return CrossByPad(Q.TimoMap,"PantanoOlvido");if(blocked)yield break;
                scene="PantanoOlvido";
            }
            if(scene=="PantanoOlvido")
            {
                var region=FindAnyObjectByType<Q>();
                if(!Q.Voices)
                {
                    var companionPath=region.CompanionWalk;
                    if(!region.AtTheHut)
                    {
                        int nearest=Enumerable.Range(0,companionPath.Count)
                            .OrderBy(i=>Flat(companionPath[i].position-Motor.transform.position).sqrMagnitude).First();
                        foreach(var step in companionPath.Skip(nearest))
                        {
                            yield return Travel(step.position,.56f);if(blocked)yield break;
                            yield return WaitFor(()=>region.AtTheHut || Vector3.Distance(region.Companion.position,step.position)<2.4f,7);
                        }
                    }
                    yield return WaitFor(()=>region.AtTheHut,5);
                    if(!Q.Has(Q.Echo))
                    {
                        if(!region.TrackingLight)yield return Use(Spot("pantano.voz.caseta"));
                        if(blocked)yield break;
                        if(region.LitKnots==0)yield return TraceTheWindow(region,(p,r)=>Travel(p,r),Check);
                        else
                        {
                            if(region.LitKnots==1)
                            {
                                yield return Travel(region.ReturnFoot,.5f);
                                yield return WaitFor(()=>region.LitKnots==2,4);
                            }
                            yield return Travel(region.GlassFoot,.65f);
                            yield return WaitFor(()=>Q.Has(Q.Echo) && !Cutscene.AnyPlaying && Reader.IsGameplay,16);
                        }
                    }
                    if(!Q.Has(Q.TimoVoice))yield return Use(Spot("pantano.voz.timo"));
                    if(blocked || !Check(Q.Voices,"Las dos voces abren el lector"))yield break;
                }
                var walkway=WestMeander().Concat(Meander().Skip(1)).ToArray();
                if(!Q.Has(Q.Recording))
                {
                    yield return FollowFromHere("De la caseta al lector por el meandro oeste y la terraza",walkway,walkway.Length-3);
                    if(blocked)yield break;
                    if(!Enumerable.Range(0,3).Any(i=>Q.Has(Q.Contact+i)))yield return TestReader();
                    else
                    {
                        for(int n=1;n<=3;n++)
                            if(!Q.Has(Q.Contact+(n-1)))yield return SlideContact(n);
                    }
                    if(blocked || !Check(Q.Has(Q.Recording),"Las tres voces están inscritas"))yield break;
                }
                if(!Q.Has("pantano_orden_observada"))
                {
                    yield return FollowFromHere("Al rellano del detector",walkway,walkway.Length-2);
                    yield return Use(Spot("pantano.antesala.aguja"));
                    if(blocked)yield break;
                }
                if(!Q.Has(Q.Off))
                {
                    yield return FollowFromHere("Del lector a la terraza por la pasarela",walkway,WestMeander().Length-2);
                    if(blocked)yield break;
                    var tubes=FindObjectsByType<SwampChorusPipe>().OrderBy(p=>p.transform.position.x).ToArray();
                    if(!Check(tubes.Length==3,"Se encuentran los tres conductos del Coro"))yield break;
                    // Entrar en la terraza por sus apoyos; la costura de cada máscara mira al sur.
                    yield return Travel(P(-3.62f,19.86f),.38f);
                    foreach(var tube in tubes)
                    {
                        if(tube.Broken)continue;
                        Vector3 at=tube.transform.position;
                        var pulse=Motor.GetComponent<ResonancePulse>();
                        var combat=Motor.GetComponent<CatCombat>();
                        for(int attack=0;attack<4 && !tube.Broken;attack++)
                        {
                            if(Motor.transform.position.z<18.5f)
                                yield return Route("Regresar desde las tablas secas por la rampa",Meander()[1],Meander()[0],P(-3.62f,19.86f));
                            Vector3 away=Flat(Motor.transform.position-at).normalized;
                            if(away.sqrMagnitude<.5f)away=Vector3.back;
                            yield return Travel(at+away*1.54f,.15f);if(blocked)yield break;
                            yield return WaitFor(()=>pulse.CooldownRemaining<=0 && !combat.BlocksPulse && !Motor.IsLocked,4);
                            yield return Press(GamepadButton.North);
                            yield return WaitFor(()=>tube.Open,.6f);
                            if(!tube.Open)continue;
                            yield return Travel(at+away*.56f,.14f);if(blocked)yield break;
                            yield return HoldState(new GamepadState { leftStick=StickFor(Flat(at-Motor.transform.position)) }
                                .WithButton(GamepadButton.West),.12f);
                            yield return WaitFor(()=>tube.Broken,1);
                        }
                        if(!Check(tube.Broken,"El pulso y el zarpazo rompen "+tube.name))yield break;
                    }
                    yield return Use(Spot("pantano.coro.descarga"));if(blocked)yield break;
                    yield return WaitFor(()=>!Cutscene.AnyPlaying && Reader.IsGameplay && !Motor.IsLocked,15);
                }
                if(!Q.Has(Q.Master))
                {
                    if(FindAnyObjectByType<Q>().InLaboratory)
                    {
                        yield return Use(Spot(Q.LaboratoryMaster));
                        if(blocked || !Check(Q.Has(Q.Master),"La bobina se recoge en el banco tras reanudar"))yield break;
                    }
                    else
                    {
                        yield return FollowFromHere("Desde las máscaras al umbral del laboratorio",walkway,walkway.Length-1);
                        if(blocked)yield break;
                        yield return LaboratoryVisit(false);
                        if(blocked || !Q.Has(Q.Master))yield break;
                    }
                }
                if(FindAnyObjectByType<Q>().InLaboratory){yield return Door(false);if(blocked)yield break;}
                yield return FollowFromHere("Del laboratorio a las tablas secas",walkway,WestMeander().Length);
                if(blocked)yield break;
                yield return CrossByPad(Q.Shelter,"Valdara");if(blocked)yield break;
            }
            if(Motor.transform.position.y>-10)
            {
                yield return FollowFromHere("Del taller al descansillo de Lira",TreeToWorkshop(),0);
                if(blocked)yield break;
                yield return Use(Spot("valdara.biblioteca.entrada"));
                yield return WaitFor(()=>Motor.transform.position.y < -10 && !Motor.IsLocked,8);
            }
            foreach(string id in new[]{"firma_archivo","firma_bobina","registro"})
            {
                string flag=id=="firma_archivo"?Q.ProtectedStamp:id=="firma_bobina"?Q.MasterStamp:Q.Memory;
                if(Q.Has(flag))continue;
                yield return Use(Spot("valdara.pantano."+id));if(blocked)yield break;
            }
            if(!Check(Q.Has(Q.Memory) && Q.Has(Q.Detector) && Notebook.Entries.Any(e=>e.Evidence.Id==Q.Memory),
                     "La bobina, la hoja original y el cotejo acreditan Memoria en el archivo"))yield break;
            var save=FindAnyObjectByType<SaveSystem>();
            int writes=save.SavesWritten;
            save.RequestSave("Campaña continua · Cambio y Memoria");
            yield return WaitFor(()=>save.SavesWritten>writes,6);
            if(Check(save.SavesWritten>writes,"Partida con ambos testimonios escrita para Aldea"))
                File.Copy(save.FilePath,Path.Combine(output,"campana-para-aldea.json"),true);
        }

        IEnumerator Take(string id)
        {
            var point = Spot(id);
            if (!Check(point && Ready(id), "Se ofrece " + id))
            {
                blocked = true;
                yield break;
            }
            if (changeFirst && (id == "pantano.voz.caseta" || id == "pantano.voz.timo"))
            {
                yield return Use(point);
            }
            else
            {
                point.Interact(Interactor);
                yield return Frames(2);
            }
            if (id == "pantano.voz.caseta" && !Q.Has(Q.Echo))
                yield return TraceTheWindow(FindAnyObjectByType<Q>(), (p,r) => Travel(p,r), Check);
        }
        IEnumerator TravelTo(string id, string scene)
        {
            yield return WaitFor(() => !Motor.IsBusy && !Motor.IsLocked && Ready(id), 5);
            var door = Spot(id) as RegionPassage;
            if (!Check(door && Ready(id), "Puerta disponible " + id))
            {
                blocked = true;
                yield break;
            }
            door.Interact(Interactor);
            yield return WaitFor(() => SceneManager.GetActiveScene().name == scene, 18);
            if (!Check(SceneManager.GetActiveScene().name == scene, "Escena de llegada " + scene))
            {
                blocked = true;
                yield break;
            }
            Bind();
            yield return WaitFor(() => !Motor.IsLocked, 5);
        }
        protected override IEnumerator Checks()
        {
            Bind();
            if(walkCampaign){yield return CampaignWalk();yield break;}
            if(contactsOnly){yield return TestReader();yield break;}
            if (eiraOnly) { yield return EiraJourney(); yield break; }
            if (laboratoryOnly)
            {
                yield return LaboratorySample();
                yield break;
            }
            if (SceneManager.GetActiveScene().name == "PantanoOlvido")
            {
                var local = FindAnyObjectByType<SaveSystem>();
                Check(!Q.Has(Q.Started) && local && Path.GetFileName(local.FilePath) == "pantano_guardado.json",
                      "El Pantano abierto directamente usa el archivo local");
                Check(!Ready(Q.Pier) && !Ready(Q.Shelter) && !Ready("pantano.voz.timo"),
                      "Una visita directa no entra en campaña por el refugio");
                Check(Spot("pantano.refugio.lampara") && Spot("pantano.laboratorio.bobina"),
                      "La visita directa conserva las inspecciones de la muestra");
                yield break;
            }
            if (!Check(SceneManager.GetActiveScene().name == "Valdara", "Empieza en una copia de prueba de Valdara"))
                yield break;
            var timo = Spot("valdara.pantano.timo");
            if (continuing)
            {
                if(!Check(timo && Ready("valdara.pantano.timo") && Q.Has("testimonio_cambio") && Notebook.Entries.Any(e=>e.Evidence.Id=="testimonio_cambio"),"La campaña conserva el testimonio de la Guardiana y la pista de Nara"))yield break;
            }
            else
            {
                if (!Check(timo && !Ready("valdara.pantano.timo"), "Sin la pista de Lira el Pantano sigue cerrado")) yield break;
                GameState.SetFlag("nara_rutas_leidas");
                if (changeFirst) GameState.SetFlag("testimonio_cambio");
            }
            yield return Take("valdara.pantano.timo");
            yield return Take("valdara.pantano.provisiones");
            Check(!Ready("valdara.pantano.refugios"), "Las provisiones solas no preparan la lámpara");
            yield return Take("valdara.pantano.lampara");
            yield return Take("valdara.pantano.refugios");
            yield return TravelTo(Q.TimoMap, "PantanoOlvido");
            if (blocked)
                yield break;
            var saves = FindAnyObjectByType<SaveSystem>();
            Check(Q.Has(Q.Started) && saves && Path.GetFileName(saves.FilePath) == "valdara_guardado.json",
                  "El Pantano usa el archivo de la expedición y reconoce el viaje");
            Check(Q.Has("testimonio_cambio") == changeFirst && Ready(Q.Pier) && Ready(Q.Shelter),
                  "La entrada admite Memoria primero y deja regresar sin completar el Coro");
            Check(!Ready("pantano.laboratorio.maestra"), "La muestra interior no entrega bobina antes de la descarga");
            var investigation = FindAnyObjectByType<Q>();
            Check(!Ready("pantano.voz.timo"), "El gesto del embarcadero no se confunde con las dos voces en la caseta");
            foreach (var step in investigation.CompanionWalk)
            {
                yield return Travel(step.position, .72f);
                if (blocked)
                    yield break;
                yield return WaitFor(() => Vector3.Distance(investigation.Companion.position, step.position) < 2.5f ||
                                           investigation.AtTheHut,
                                     7);
            }
            yield return WaitFor(() => investigation.AtTheHut, 5);
            if (!Check(investigation.AtTheHut, "Timo llegó por las pasarelas a la caseta junto al jugador"))
                yield break;
            yield return Take("pantano.voz.caseta");
            Check(!Ready("pantano.antesala.bobina"), "Sólo la caseta no demuestra cuál de las dos voces es presente");
            yield return Reload("En la caseta, tras escuchar la voz de la ventana");
            if (blocked) yield break;
            investigation = FindAnyObjectByType<Q>();
            if (!Check(investigation && investigation.AtTheHut && Ready("pantano.voz.timo") &&
                       Q.Has(Q.Echo) && !Q.Has(Q.TimoVoice) &&
                       ValdaraGuide.Swamp(investigation).Target == "pantano.voz.timo",
                       "Al cargar, Timo sigue junto a la caseta y se puede contrastar el gesto pendiente")) yield break;
            yield return Take("pantano.voz.timo");
            yield return Take("pantano.antesala.bobina");
            yield return Take("pantano.antesala.lector");
            foreach (int n in new[] { 3, 1, 3 })
                yield return SlideContact(n);
            Check(!Q.Has(Q.Recording) && Q.Has(Q.Contact + "2") && !Q.Has(Q.Contact + "2.puesto"),
                  "Desconectar preserva el contacto registrado antes de completar los tres");
            yield return Take("pantano.antesala.auricular");
            yield return SlideContact(2);
            Check(Q.Has(Q.Recording) && !Q.Has(Q.Memory) && !Q.Has(Q.Detector),
                  "Voces, testimonio y detector son hitos independientes");
            yield return Take("pantano.antesala.aguja");
            var pipe = FindObjectsByType<SwampChorusPipe>().OrderBy(t => t.transform.position.x).ToArray();
            if (!Check(pipe.Length == 3, "Hay tres objetivos en la isla del Coro"))
                yield break;
            var hit = new Hit { Source = Motor.gameObject, Amount = 1, Chain = 1 };
            pipe[0].TakeHit(hit);
            Check(!pipe[0].Broken && !Ready("pantano.coro.descarga"),
                  "El junco sin abrir y la palanca con presión aguantan");
            if (changeFirst)
            {
                // Esta colocación a los pies del primer tubo aísla la prueba de combate con mando del trayecto hasta la
                // isla.
                var target = pipe[0].transform;
                Vector3 feet = target.position + Vector3.back * .63f + Vector3.up * .025f;
                Motor.Teleport(feet, Quaternion.LookRotation(Vector3.forward));
                yield return WaitFor(
                    () => director.Target == ElBosque.Cameras.CameraDirector.Mode.Iso && director.IsCameraSafe, 3);
                yield return Press(GamepadButton.North);
                yield return WaitFor(() => pipe[0].Open, 1.6f);
                yield return Press(GamepadButton.West);
                yield return WaitFor(() => pipe[0].Broken, 1.6f);
                Check(pipe[0].Broken, "El pulso y el zarpazo del mando rompen el primer conducto por colisión real");
            }
            else
            {
                pipe[0].Resonate(Motor.GetComponent<ResonancePulse>());
                pipe[0].TakeHit(hit);
            }
            yield return TravelTo(Q.Shelter, "Valdara");
            if (blocked)
                yield break;
            Check(!Ready("valdara.pantano.firma_bobina") && Ready(Q.TimoMap),
                  "El refugio deja regresar incluso con la primera rotura y sin sellos");
            yield return TravelTo(Q.TimoMap, "PantanoOlvido");
            if (blocked)
                yield break;
            pipe = FindObjectsByType<SwampChorusPipe>().OrderBy(t => t.transform.position.x).ToArray();
            Check(pipe.Count(p => p.Broken) == 1 && Q.Has(Q.Recording),
                  "Vuelven el estado del Coro y la grabación tras la salida intermedia");
            hit.Source = Motor.gameObject;
            foreach (var tube in pipe)
            {
                tube.Resonate(Motor.GetComponent<ResonancePulse>());
                tube.TakeHit(hit);
                Check(tube.Broken, "La costura expuesta cede con un zarpazo");
            }
            yield return Take("pantano.coro.descarga");
            // El ensayo general usa estaciones situadas entre islas. La prueba específica
            // también cubre el meandro completo, la descarga con mando y la lectura opcional.
            Motor.Teleport(new Vector3(6.70f,.81f,9.03f),Quaternion.Euler(0,31,0));
            yield return LaboratoryVisit(false);
            if (blocked || !Q.Has(Q.Master)) yield break;
            yield return TravelTo(Q.Pier, "Valdara");
            if (blocked)
                yield break;
            Check(!Ready("valdara.pantano.registro"), "Encontrar la bobina no verifica la firma automáticamente");
            yield return Take("valdara.pantano.firma_archivo");
            yield return Take("valdara.pantano.firma_bobina");
            yield return Take("valdara.pantano.registro");
            Check(Q.Has(Q.Memory) && Q.Has(Q.Detector) && Q.Has("testimonio_cambio") == changeFirst,
                  "El cotejo independiente verifica Memoria y conserva la otra rama");
            yield return Take("valdara.pantano.mora");
            yield return Take("valdara.pantano.mora");
            Check(Q.Has(Q.MoraPaused) && !Q.Has(Q.MoraHeard), "Mora puede interrumpir la primera escucha");
            yield return Take("valdara.pantano.mora");
            yield return Take("valdara.pantano.mora");
            Check(Q.Has(Q.MoraHeard) && Notebook.Entries.Count(e => e.Evidence.Id == Q.Memory) == 1 &&
                      Notebook.Entries.Count(e => e.Evidence.Id == "voces_mora_eira") == 1,
                  "Se puede retomar y volver a escuchar sin duplicar pruebas");
            if (continuing)
            {
                // La partida de la siguiente región llega por el viaje normal de vuelta a la biblioteca.
                foreach(var id in new[]{GardenPassage.Map,GardenPassage.Sign})
                {
                    // El viaje al Jardín sale por el arco del claro: primero la puerta de la biblioteca.
                    if (id == GardenPassage.Map)
                    {
                        yield return Take("valdara.biblioteca.salida");
                        if (blocked) yield break;
                        yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe,6);
                    }
                    var previous=SceneManager.GetActiveScene().name;
                    var gate=Spot(id) as GardenPassage;
                    yield return WaitFor(()=>gate && gate.GetAvailability(Interactor,out _)==Availability.Ready,5);
                    if(!Check(gate && Ready(id),"El enlace con el Jardín sigue disponible tras cotejar Memoria: "+id))yield break;
                    gate.Interact(Interactor);
                    yield return WaitFor(()=>SceneManager.GetActiveScene().name!=previous,16);
                    Bind();yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe,5);
                }
                // La vuelta llega bajo el arco: se entra de nuevo y la partida que sigue se guarda en la biblioteca, como antes.
                yield return Take("valdara.biblioteca.entrada");
                if (blocked) yield break;
                yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe,6);
                var save=FindAnyObjectByType<SaveSystem>();
                yield return WaitFor(()=>!Motor.IsBusy && !Motor.IsLocked,4);
                int previousWrites=save.SavesWritten;
                save.RequestSave("Cambio y Memoria · biblioteca de Valdara");
                yield return WaitFor(()=>save.SavesWritten>previousWrites,5);
                if(Check(save.SavesWritten>previousWrites && Q.Has(Q.Memory) && Q.Has("testimonio_cambio") &&
                    Notebook.Entries.Any(e=>e.Evidence.Id=="testimonio_cambio") && Notebook.Entries.Any(e=>e.Evidence.Id==Q.Memory),
                    "Los dos testimonios verificados llegan a la biblioteca en la misma campaña"))
                    File.Copy(save.FilePath,Path.Combine(output,"campana-para-aldea.json"),true);
            }
        }
    }
}
#endif
