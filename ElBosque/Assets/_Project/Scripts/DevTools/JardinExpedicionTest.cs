#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Combat;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>Comienza al cerrar C04.04. El gato juega el resto de los hitos y cambia de región con los controles reales.</summary>
    public sealed class JardinExpedicionTest : RecorridoConMandoTest
    {
        const string First = "firma_nara_cotejada/folio/0";
        const string Second = "firma_nara_cotejada/folio/1";
        const string Compared = "firma_nara_cotejada";
        const string TravelOut = "valdara.expedicion.jardin";
        const string TravelBack = "jardin.expedicion.valdara";
        const string NaraBook = "valdara.biblioteca.firma_nara";
        const string Checked = "jardin_marca_persistente";
        static string folder;
        static bool fromCeremony;
        static int plazaVisit = -1;
        string originalBag;
        string[] originalEvidence;
        string originalNote;
        byte[] gardenSlot;
        string originalLibrarySave;
        Vector3 originalLibraryPosition;
        protected override string OutputFolder => folder;
        protected override string Title => "De la firma de Nara a la fuente del Jardín";

        public static void Run(string output,bool useCeremonySave=false)
        {
            plazaVisit = -1;
            folder = output;
            fromCeremony=useCeremonySave;
            Directory.CreateDirectory(output);
            Launch<JardinExpedicionTest>();
        }

        public static void RunPlaza(string output,int visit)
        {
            folder = output;
            plazaVisit = visit;
            Directory.CreateDirectory(output);
            Launch<JardinExpedicionTest>();
        }

        IEnumerator LlegadaDePlaza(int visit)
        {
            bool fuente = visit == 0;
            if(!Check(Scene=="JardinUltimo" && GameState.HasFlag(GardenFountainLoop.Expedition),"La expedición del Jardín está activa")) yield break;
            var target=Spot(fuente ? GardenFountainLoop.StationId : GardenGuardian.Stag);
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe && ReferenceEquals(Interactor.Current,target),5);
            if(!Check(target && ReferenceEquals(Interactor.Current,target) && Interactor.CurrentAvailability==Availability.Ready,
                "El enfoque inicial ofrece la acción: "+target?.Prompt))yield break;
            if(fuente && !Check(!GameState.HasFlag(GardenFountainLoop.Observed),"Todavía no se ha observado la fuente"))yield break;
            if(!fuente && !Check(GardenGreenhouse.Finished && !GameState.HasFlag(GardenGuardian.Consent),
                "El altar está leído y la Guardiana sigue esperando"))yield break;
            yield return Press(GamepadButton.South);
            if(fuente)
            {
                yield return WaitFor(()=>GameState.HasFlag(GardenFountainLoop.Observed),9);
                if (!Check(GameState.HasFlag(GardenFountainLoop.Observed) && !GameState.HasFlag(GardenFountainLoop.Marked),
                    "A permite observar la salpicadura y deja la tiza pendiente")) yield break;
                var loop = Fountain;
                if (!Check(!loop.PathInBloom, "La hilera baja sigue cerrada antes del cotejo")) yield break;
                yield return Use(loop);
                yield return WaitFor(() => loop.CanCompare && Reader.IsGameplay && director.IsCameraSafe, 20);
                if (!Check(loop.CanCompare && loop.ChalkVisible, "La gota se repite junto a la huella de tiza")) yield break;
                yield return Use(loop);
                yield return WaitFor(() => loop.PathInBloom, 2);
                if (!Check(loop.PathInBloom, "Al comparar aparece el camino de corolas bajas")) yield break;
                var first = loop.FirstPathBloom;
                yield return Travel(first, .7f);
                if (blocked) yield break;
                Check(Flat(Motor.transform.position - first).magnitude < .85f, "El mando alcanza las primeras flores del rodeo desde el brocal");
            }
            else
            {
                var guardian=FindAnyObjectByType<GardenGuardian>();
                yield return WaitFor(()=>guardian && guardian.InEncounter,4);
                Check(guardian && guardian.InEncounter && guardian.BindingsLeft==3,
                    "A inicia el encuentro con las tres raíces sujetas");
            }
        }

        static string Scene => SceneManager.GetActiveScene().name;
        static string Note => Notebook.Places.FirstOrDefault(p => p.Name == "Mi anotación en el atril")?.Note;
        static string[] Evidence => Notebook.Entries.Select(e => e.Evidence.Id).ToArray();
        static GardenFountainLoop Fountain => FindAnyObjectByType<GardenFountainLoop>();

        protected override IEnumerator Checks()
        {
            Bind();
            if (plazaVisit >= 0) { yield return LlegadaDePlaza(plazaVisit); yield break; }
            if (!Check(Scene == "Valdara", "El ensayo comienza en Valdara")) yield break;
            if (fromCeremony)
            {
                if (!Check(GameState.Reached("protagonista_registrado") && !GameState.Reached(GardenPassage.Started) &&
                    Evidence.Contains("carta_nara") && !GameState.Reached(Compared),
                    "La campaña continúa después de la ceremonia y antes de cotejar la firma de Nara")) yield break;
            }
            else yield return SituarEnLaBiblioteca();
            if (blocked) yield break;
            yield return Cotejar();
            if (blocked) yield break;
            yield return SalirDeLaBiblioteca();
            if (blocked) yield break;
            yield return Pasaje(TravelOut, "JardinUltimo");
            if (blocked) yield break;
            if (fromCeremony)
            {
                Check(GameState.Reached(GardenPassage.Started) && !GameState.Reached(GardenFountainLoop.Observed),
                    "El mapa de Lira abre la primera visita sin adelantar la investigación de la fuente");
                yield break;
            }
            yield return ComprobarLaFuente();
            if (blocked) yield break;
            yield return Route("De la fuente al arco de regreso", P(-1.15f,-6.4f), P(-1.65f,-10.4f), P(-1.6f,-14.25f));
            if (blocked) yield break;
            yield return Pasaje(TravelBack, "Valdara");
            if (blocked) yield break;
            var arco = Spot(TravelOut);
            Check(arco && Flat(Motor.transform.position - arco.transform.position).magnitude < 1.4f && arco.GetAvailability(Interactor, out _) == Availability.Ready,
                "Regresar deja al gato bajo el arco de Lira, con sus controles");
            yield return WaitFor(() => File.ReadAllText(FindAnyObjectByType<SaveSystem>().FilePath).Contains("Llegada · Valdara"), 4);
            Check(File.ReadAllText(FindAnyObjectByType<SaveSystem>().FilePath).Contains("Llegada · Valdara"), "La captura de destino queda en Valdara al volver");
            ConservaLaPartida();
            yield return Photo("11-regreso-al-arco");
            yield return EntrarEnLaBiblioteca();
            if (blocked) yield break;
            yield return ConversarSobreLaFuente();
            if (blocked) yield break;
            yield return Use(Spot("valdara.registro.cuaderno_casa"));
            if (blocked) yield break;
            yield return WaitFor(() => director.Reading && director.Reading.Settled, 5);
            Check(director.Reading && director.Reading.Settled && Note == originalNote, "Al volver se relee el cuaderno personal en su propio atril");
            yield return CerrarLibro();
            yield return CargarSlotDelJardinDesdeValdara();
            if (blocked) yield break;
            yield return ContinuarDesdeElTitulo();
            if (blocked) yield break;
            yield return CargarFormatoAnterior();
            if (!blocked) Log("Fin de la expedición, carga cruzada, título y compatibilidad de guardado.");
        }

        IEnumerator SituarEnLaBiblioteca()
        {
            foreach (var flag in new[]{"bienvenida_valdara","llegada_plaza","mora_entrada","brumo_conocido","prueba_cinta_preservada","noche","amanecer","brumo_mapa","pip_desplazado","molino_restaurado","lira_espera","lira_placa","biblioteca_cotejada","biblioteca_concluida","registro_refugios","refugio_entregado","plaza_mora_llego","memoria_compartida","arraigos_comunitarios","ceremonia_preparada","ceremonia_nota_casa","ceremonia_soporte_tocado","protagonista_registrado"}) GameState.SetFlag(flag);
            foreach (var hit in new[]{"valdara.encuentro_noche","valdara.molino.puerta","valdara.molino.copia_placa","plaza/testigos_al_archivo","ceremonia/testigo_regresa","fin/registro_visto"}) GameState.TryConsume(hit);
            GameState.SetValue("noche/paso", (int)NightSequence.Step.Dawn);
            foreach (var film in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if (film.PlayWhen == "bienvenida_valdara" || film.PlayWhen == "prueba_cinta_preservada") film.Resolve();
            var catalog = Resources.FindObjectsOfTypeAll<GameDatabase>().First(c => c.FindEvidence("envio_refugio"));
            foreach (var id in new[]{"carta_nara", "cinta_pip", "envio_refugio"})
                Notebook.Record(catalog.FindEvidence(id), "Partida situada tras el registro con Lira");
            var ribbon = Resources.FindObjectsOfTypeAll<ItemDefinition>().First(i => i.Id == "cinta");
            if (Inventory.Count(ribbon) == 0) Inventory.Add(ribbon,1);
            Motor.GetComponent<Health>().Restore(2,0);
            GameSettings.SetShowObjective(true);
            // Única colocación manual del gato; el resto se juega a pie o con el viaje y la carga del juego.
            Teleport(new Vector3(-38.5f,-23.98f,39.82f), 0);
            yield return Wait(.75f);
            yield return Reload("Registro completado en la biblioteca");
            if (blocked) yield break;
            originalLibrarySave=File.ReadAllText(FindAnyObjectByType<SaveSystem>().FilePath);
            originalLibraryPosition=Motor.transform.position;
            originalBag = Bag();
            originalNote = Note;
            originalEvidence = Evidence;
            bool coherent = !string.IsNullOrEmpty(originalNote) && originalNote.Contains("lápiz") &&
                            originalEvidence.Contains("cuaderno_enlazado") && originalEvidence.Contains("carta_nara") &&
                            !GameState.Reached(Compared) && !GameState.Reached(Checked);
            if (!Check(coherent,"Partida situada con la carta exterior, la nota propia y la expedición por descubrir")) blocked = true;
            var trip = Spot(TravelOut);
            Check(!trip || trip.GetAvailability(Interactor, out _) != Availability.Ready, "Antes del cotejo no se ofrece viajar al Jardín");
        }

        // El viaje sale por el arco de raíces del claro: la puerta, el pie de la escalera (rodeando la barandilla) y el arco.
        IEnumerator SalirDeLaBiblioteca()
        {
            // Si queda abierta una conversación (con sus opciones), el gato está quieto: se cierra con B antes de andar.
            Log($"Antes de salir: gato {Motor.transform.position:F2}, quieto={Motor.IsLocked}, charla={talk && talk.IsRunning}, gameplay={Reader.IsGameplay}");
            if (talk && talk.IsRunning)
            {
                yield return Lines();
                // Las dos preguntas sobre la nota de Nara no ofrecen salida: se pregunta por el Jardín, que es adonde va.
                if (talk.ShowingChoices && talk.Choices.Any(c => c.target == "nara_pista_jardin"))
                {
                    yield return Choose("nara_pista_jardin");
                    yield return Lines();
                }
                else yield return Press(GamepadButton.East);
                yield return WaitFor(() => !talk.IsRunning, 4);
            }
            // Desde la mesa o desde Lira, primero al paso libre delante de la puerta (el mismo punto donde se llega al entrar).
            var puerta = Spot("valdara.biblioteca.salida");
            var paso = puerta.InteractionPoint + new Vector3(0, 0, 2.15f);
            paso.y = Motor.transform.position.y;
            yield return Route("Hasta la puerta de la biblioteca", paso);
            if (blocked) { Log($"Parado en {Motor.transform.position:F2}, quieto={Motor.IsLocked}, charla={talk && talk.IsRunning}, gameplay={Reader.IsGameplay}, libre el destino={Motor.IsSpaceFree(paso)}"); yield break; }
            yield return Use(puerta);
            if (blocked) yield break;
            yield return WaitFor(() => Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 6);
            var umbral = Spot("valdara.biblioteca.entrada").transform;
            yield return Route("De la puerta al pie de la escalera", umbral.TransformPoint(new Vector3(0,0,-2.75f)), umbral.TransformPoint(new Vector3(0,0,-5.45f)));
        }

        IEnumerator EntrarEnLaBiblioteca()
        {
            var umbral = Spot("valdara.biblioteca.entrada").transform;
            yield return Route("Del arco a la puerta de Lira", umbral.TransformPoint(new Vector3(0,0,-5.45f)), umbral.TransformPoint(new Vector3(0,0,-2.75f)), umbral.TransformPoint(new Vector3(0,0,-1f)));
            if (blocked) yield break;
            yield return Use(Spot("valdara.biblioteca.entrada"));
            if (blocked) yield break;
            yield return WaitFor(() => director.Zone && director.Zone.ZoneId == "valdara.biblioteca.archivo" && !Motor.IsLocked && director.IsCameraSafe, 6);
        }

        IEnumerator Cotejar()
        {
            yield return Use(Npc("Lira_DosCopias"));
            if (blocked) yield break;
            spoken.Clear();
            yield return Lines();
            if (!Check(GameState.Reached("nara_nota_ofrecida") && !talk.IsRunning, "Lira presenta la nota del archivo aislado")) { blocked = true; yield break; }
            yield return AbrirDocumentos();
            if (blocked) yield break;
            yield return Photo("01-la-carta-y-la-nota");
            yield return Press(GamepadButton.South);
            Check(!GameState.Reached(First) && !GameState.Reached(Compared), "Una atribución errónea deja ambas pruebas pendientes");
            yield return Press(GamepadButton.DpadDown);
            yield return Press(GamepadButton.South);
            Check(GameState.Reached(First) && !GameState.Reached(Second), "El renglón de la escritura acredita solo la primera coincidencia");
            yield return CerrarLibro();
            yield return Reload("Cotejo de Nara, primer indicio");
            if (blocked) yield break;
            Check(GameState.Reached(First) && !GameState.Reached(Second), "Salir, guardar y cargar conserva la escritura cotejada");
            yield return AbrirDocumentos();
            if (blocked) yield break;
            yield return Press(GamepadButton.DpadRight);
            yield return WaitFor(() => director.Reading && director.Reading.Settled && director.Reading.Spread == 1, 3);
            yield return Photo("02-firma-de-campanera");
            yield return Press(GamepadButton.South);
            Check(GameState.Reached(Second) && GameState.Reached(Compared), "La firma de campanera completa las dos coincidencias");
            var signature = Notebook.Entries.FirstOrDefault(e=>e.Evidence.Id=="firma_campanera_nara").Evidence;
            Check(signature && signature.Description.Contains("Cambio") && signature.Description.Contains("Memoria"),
                  "El cuaderno reúne la firma de Nara y las pistas de Cambio y Memoria");
            yield return CerrarLibro();
            yield return Use(Npc("Lira_DosCopias"));
            if (blocked) yield break;
            spoken.Clear(); yield return Lines();
            string clues = string.Join(" ",spoken).ToLowerInvariant();
            if (!Check(GameState.Reached("nara_rutas_leidas") && clues.Contains("jardín") && clues.Contains("pantano"),
                  "Lira permite distinguir la pista de Cambio en el Jardín y la de Memoria en el Pantano")) { blocked = true; yield break; }
        }

        IEnumerator AbrirDocumentos()
        {
            yield return Use(Spot(NaraBook));
            if (blocked) yield break;
            yield return WaitFor(() => director.Reading && director.Reading.Settled, 4);
            if (!Check(director.Reading && director.Reading.Settled && director.Reading.Comparing && director.Reading.SpreadCount == 2,
                 "La carta y la nota se hojean físicamente en dos pliegos")) blocked = true;
        }

        IEnumerator CerrarLibro()
        {
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !director.Reading && director.IsCameraSafe && Reader.IsGameplay, 4);
            if (!Check(!director.Reading && Reader.IsGameplay, "Cerrar los folios devuelve el mando")) blocked = true;
        }

        IEnumerator Pasaje(string id, string scene)
        {
            yield return Use(Spot(id));
            if (blocked) yield break;
            yield return WaitFor(() => Scene == scene, 12);
            if (Scene != scene) { Stop("El viaje no llegó a "+scene); yield break; }
            yield return Frames(5); Bind();
            yield return WaitFor(() => Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 6);
            if (!Check(Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, "El pasaje devuelve el mando en "+scene)) blocked=true;
        }

        void ConservaLaPartida()
        {
            Check(Motor.GetComponent<Health>().Current == 2, "Se conservan los dos corazones con los que partió el gato");
            Check(Bag()==originalBag && originalEvidence.All(id=>Evidence.Contains(id)) && Note==originalNote,
                  "El viaje conserva inventario, carta, cuaderno enlazado y anotación elegida");
            Check(GameState.Reached("nara_rutas_leidas") && GameState.Reached(Checked) &&
                  Evidence.Contains("firma_campanera_nara") && Notebook.Places.Any(p=>p.Name=="Fuente del Último Atardecer" && p.Note.Contains("huella")),
                  "Se conservan la firma de Nara, la ruta descifrada y la observación de la huella en el cuaderno");
        }

        IEnumerator ComprobarLaFuente()
        {
            if (!Check(GameState.Reached("jardin_expedicion_iniciada") && Fountain && director.Target == CameraDirector.Mode.Iso,
                 "El arco sur recibe al gato con control ISO y el bucle en escena")) { blocked = true; yield break; }
            Check(Flat(Motor.transform.position - P(-1.6f,-14.5f)).magnitude < 1.8f, "La llegada está junto a la entrada sur");
            yield return Photo("03-llegada-al-jardin");
            yield return Route("Del arco a la fuente",P(-1.65f,-10.4f),P(-1.15f,-6.4f),P(0,-4.4f));
            if (blocked) yield break;
            var loop=Fountain;
            yield return Use(loop);
            if (blocked) yield break;
            yield return WaitFor(()=>GameState.Reached("jardin_fuente_observada"),12);
            if(!Check(GameState.Reached("jardin_fuente_observada") && !loop.ChalkVisible, "El gato presencia primero la salpicadura; la losa sigue limpia")) {blocked=true; yield break;}
            // Marcar justo antes del siguiente impacto comprueba que la misma vuelta no basta.
            yield return WaitFor(()=>loop.Phase>2.06f && loop.Phase<2.23f,7);
            int markedCycle=loop.Cycles;
            if (!Check(loop.Phase>2.05f && loop.Phase<2.24f,"El gato empieza a marcar antes de la próxima caída, dentro de la misma vuelta")) {blocked=true;yield break;}
            yield return Use(loop);
            if (blocked) yield break;
            if(!Check(GameState.Reached("jardin_losa_marcada") && loop.ChalkVisible && !GameState.Reached(Checked),
                  "La marca de tiza aparece al escribirla y la comparación queda pendiente")) {blocked=true; yield break;}
            yield return WaitFor(()=>loop.Phase>GardenFountainLoop.Impact+.07f,1);
            if (!Check(loop.Cycles==markedCycle && loop.Phase>=GardenFountainLoop.Impact && !loop.CanCompare,
                "La caída inmediata tras trazar no abre el cotejo hasta que el jardín reinicia la vuelta")) {blocked=true;yield break;}
            yield return Photo("04-tiza-en-la-losa");
            yield return Press(GamepadButton.Start);
            float phase = loop.Phase;
            int cycles = loop.Cycles;
            yield return new WaitForSecondsRealtime(.6f);
            Check(Reader.IsPaused && Mathf.Abs(loop.Phase-phase)<.001f && loop.Cycles==cycles && !GameState.Reached(Checked),
                  "El menú de pausa detiene la salpicadura y conserva la marca");
            if(Reader.IsPaused) yield return Press(GamepadButton.Start);
            yield return WaitFor(()=>Reader.IsGameplay,3);
            // Guardar antes de la segunda observación y alejarse físicamente durante un ciclo.
            yield return Reload("Marca trazada, sin comparar");
            if(blocked)yield break;
            loop=Fountain;
            if(!Check(loop && loop.ChalkVisible && !loop.CanCompare && !GameState.Reached(Checked), "Cargar en el Jardín restituye el trazo sin adelantar la comparación")) {blocked=true;yield break;}
            yield return Route("Apartarse del borde",P(-1.15f,-7.4f),P(-1.65f,-10.4f));
            if(blocked)yield break;
            yield return Wait(5.05f);
            Check(!loop.CanCompare && !GameState.Reached(Checked),"Un ciclo lejos de la fuente deja pendiente presenciar la salpicadura");
            yield return Route("Regresar a la misma losa",P(-1.15f,-6.4f),P(0,-4.4f));
            if(blocked)yield break;
            yield return CapturarCiclo(loop);
            if(blocked)yield break;
            yield return GrabarUnCiclo(loop);
            yield return WaitFor(()=>loop.CanCompare,10);
            yield return Use(loop);
            if(blocked)yield break;
            if(!Check(GameState.Reached(Checked) && loop.ChalkVisible, "Comparar a pie de fuente registra que la marca permanece")) {blocked=true;yield break;}
            yield return Photo("10-comprobacion-del-cambio");
            ConservaLaPartida();
            var save=FindAnyObjectByType<SaveSystem>();
            save.RequestSave("Delante de la marca de la fuente");
            yield return WaitFor(()=>!save.SavePending,5);
            if(save.SavePending || !save.HasSave) {Stop("No se pudo guardar el Jardín");yield break;}
            gardenSlot=File.ReadAllBytes(save.FilePath);
        }

        IEnumerator CapturarCiclo(GardenFountainLoop loop)
        {
            var flowers = FindObjectsByType<SkinnedMeshRenderer>().Where(r=>r.name.StartsWith("Corolas del") && !r.name.StartsWith("Corolas del camino")).OrderBy(r=>r.name).ToArray();
            var shapes = Resources.FindObjectsOfTypeAll<Transform>()
                .Where(t=>t.gameObject.scene == loop.gameObject.scene && t.name.StartsWith("Gota lateral"))
                .OrderBy(t=>t.name).ToArray();
            if(!Check(flowers.Length==3 && shapes.Length==3, "Hay tres grupos de corolas y tres gotas animadas en el mundo")) {blocked=true;yield break;}
            int before=loop.Cycles;
            yield return WaitFor(()=>loop.Cycles>before,7);
            if(!Check(loop.Cycles==before+1,"El ciclo de la fuente vuelve a empezar en presencia del gato")) {blocked=true;yield break;}
            float start=Time.time;
            int reference=loop.Cycles;
            yield return WaitFor(()=>loop.Phase>.85f,3);
            var weights=flowers.Select(r=>r.GetBlendShapeWeight(0)).ToArray();
            Check(weights.Max()-weights.Min()>60,"A la primera señal, las corolas del camino se encuentran en fases distintas");
            yield return Photo("05-primera-fase");
            yield return WaitFor(()=>loop.Phase>2.75f,4);
            var centres=shapes.Select(t=>t.position).ToArray();
            var active=shapes.Select(t=>t.gameObject.activeInHierarchy).ToArray();
            var crown=GameObject.Find("Corona de agua");
            Check(crown && active.Any(x=>x),"La caída produce una corona visible y gotas laterales");
            yield return Photo("06-segunda-fase");
            yield return WaitFor(()=>loop.Cycles>reference,6);
            float duration=Time.time-start;
            Check(Mathf.Abs(duration-GardenFountainLoop.Period)<.2f && loop.ChalkVisible && !GameState.Reached(Checked),
                  $"El ciclo se repite en {duration:F2} s con tiza visible y sin confirmar por el jugador");
            yield return WaitFor(()=>loop.Phase>.85f,3);
            float difference=flowers.Select((r,i)=>Mathf.Abs(r.GetBlendShapeWeight(0)-weights[i])).Max();
            Check(difference<12f,$"Las corolas recuperan la misma apertura, con {difference:F2} puntos de diferencia entre muestras");
            yield return Photo("07-primera-fase-siguiente");
            yield return WaitFor(()=>loop.Phase>2.75f,4);
            float shift=shapes.Select((t,i)=>Vector3.Distance(t.position,centres[i])).Max();
            Check(shapes.Select(t=>t.gameObject.activeInHierarchy).SequenceEqual(active) && shift<.08f,
                  $"La figura de las gotas se repite con {shift*100:F2} cm de diferencia entre muestras");
            yield return Photo("08-segunda-fase-siguiente");
        }

        IEnumerator CargarSlotDelJardinDesdeValdara()
        {
            var save=FindAnyObjectByType<SaveSystem>();
            // La vuelta actualiza la captura de destino. Para comprobar que una partida guardada en el Jardín se sigue abriendo desde
            // Valdara, se restituye ese slot manual antes de cargarlo.
            if (!Check(save.HasSave && gardenSlot != null, "Se conserva la captura manual escrita en el Jardín")) {blocked=true;yield break;}
            File.WriteAllBytes(save.FilePath, gardenSlot);
            if(!save.Load()) {Stop("No se pudo cargar el slot del Jardín desde Valdara");yield break;}
            yield return WaitFor(()=>Scene=="JardinUltimo",10);
            if(Scene!="JardinUltimo") {Stop("Cargar desde la biblioteca abrió "+Scene);yield break;}
            yield return Frames(8);Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay,5);
            Check(Fountain && Fountain.ChalkVisible && Flat(Motor.transform.position-P(0,-4.4f)).magnitude<2,
                "El slot abre la escena guardada y coloca al gato junto a su marca");
            ConservaLaPartida();
        }
        IEnumerator GrabarUnCiclo(GardenFountainLoop loop)
        {
            const int fotogramas = 72;
            float intervalo = GardenFountainLoop.Period/fotogramas;
            string dir=Path.Combine(folder,"fotogramas");
            Directory.CreateDirectory(dir);
            float reloj=Time.captureDeltaTime;
            int width=Mathf.Min(Screen.width,800);
            int height=Mathf.RoundToInt(width*Screen.height/(float)Screen.width);
            var buffer=RenderTexture.GetTemporary(width,height,0,RenderTextureFormat.ARGB32);
            var muestra=new Texture2D(width,height,TextureFormat.RGB24,false);
            var fin=new WaitForEndOfFrame();
            float anterior=-1, desviacion=0;
            try
            {
                Time.captureDeltaTime=intervalo;
                int inicio=loop.Cycles;
                while(loop.Cycles==inicio) yield return null;
                for(int i=0; i<fotogramas; i++)
                {
                    yield return fin;
                    float t=loop.Phase;
                    if(i>0) desviacion=Mathf.Max(desviacion,Mathf.Abs(Mathf.Repeat(t-anterior,GardenFountainLoop.Period)-intervalo));
                    anterior=t;
                    var previa=RenderTexture.active;
                    var pantalla=ScreenCapture.CaptureScreenshotAsTexture();
                    try
                    {
                        Graphics.Blit(pantalla,buffer);
                        RenderTexture.active=buffer;
                        muestra.ReadPixels(new Rect(0,0,width,height),0,0,false);
                        muestra.Apply(false);
                        File.WriteAllBytes(Path.Combine(dir,$"ciclo-{i:000}.png"),muestra.EncodeToPNG());
                    }
                    finally { RenderTexture.active=previa; Destroy(pantalla); }
                }
            }
            finally
            {
                Time.captureDeltaTime=reloj;
                RenderTexture.ReleaseTemporary(buffer);
                Destroy(muestra);
            }
            Check(desviacion<.002f,$"Película de {fotogramas} fotogramas del ciclo, separación {intervalo:F4} s y error máximo {desviacion:F4} s");
        }

        IEnumerator ConversarSobreLaFuente()
        {
            Check(!GameState.Reached("jardin_fuente_compartida"),"Volver a Valdara deja la observación pendiente de contarle a Lira");
            yield return Use(Npc("Lira_DosCopias"));
            if (blocked) yield break;
            spoken.Clear(); yield return Lines();
            if (!Check(!talk.IsRunning && GameState.Reached("jardin_fuente_compartida") &&
                 spoken.Any(line=>line.ToLowerInvariant().Contains("tiza")),
                  "Lira reconoce la prueba de tiza que el gato acaba de traer de la fuente")) {blocked=true;yield break;}
            var first=string.Join(" ",spoken);
            yield return Use(Npc("Lira_DosCopias"));
            if (blocked) yield break;
            spoken.Clear(); yield return Lines();
            Check(!talk.IsRunning && spoken.Count>0 && string.Join(" ",spoken)!=first &&
                 GameState.Reached("jardin_fuente_compartida"), "Volver a hablar con Lira ofrece un recordatorio distinto");
        }

        IEnumerator CargarFormatoAnterior()
        {
            var save=FindAnyObjectByType<SaveSystem>();
            string file=save.FilePath;
            string antiguo=Regex.Replace(originalLibrarySave, @",\s*""scene""\s*:\s*""[^""]*""", "");
            antiguo=Regex.Replace(antiguo, @",\s*""hearts""\s*:\s*\d+", "");
            if (!Check(antiguo != originalLibrarySave && !antiguo.Contains("\"scene\"") && !antiguo.Contains("\"hearts\""),
                "La copia de prueba conserva el formato de Valdara anterior a los viajes")) {blocked=true;yield break;}
            // Ejercita el mismo cargador de la pausa. Se lee el fixture una sola vez y la ranura vuelve a sus bytes previos.
            byte[] anterior=File.ReadAllBytes(file);
            bool cargada;
            try { File.WriteAllText(file,antiguo); cargada=save.Load(); }
            finally { File.WriteAllBytes(file,anterior); }
            if (!cargada) {Stop("El cargador del Jardín rechazó la partida anterior a los viajes");yield break;}
            yield return Frames(10);
            if (!Check(Scene=="Valdara","Desde el Jardín, el guardado anterior a los viajes reabre Valdara")) {blocked=true;yield break;}
            Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay,5);
            var health=Motor.GetComponent<Health>();
            Check(Vector3.Distance(Motor.transform.position, originalLibraryPosition)<.5f &&
                director.Zone && director.Zone.ZoneId=="valdara.biblioteca.archivo" && Reader.IsGameplay,
                "La partida anterior devuelve el mando en su punto guardado de la biblioteca");
            Check(health.Current==health.Max && originalBag==Bag() && originalNote==Note &&
                  originalEvidence.All(id=>Evidence.Contains(id)) && !GameState.Reached("nara_rutas_leidas"),
                  "La partida antigua recupera pruebas, nota, objetos y corazones iniciales de la escena");
        }

        static bool OpcionActiva(VisualElement panel, string opcion) =>
            panel != null && panel.Query<Label>().ToList().Any(l=>l.text=="›  "+opcion+"  ‹");

        IEnumerator ElegirEnPausa(VisualElement panel, string opcion)
        {
            for(int intento=0; intento<7 && !OpcionActiva(panel,opcion); intento++)
            {
                yield return Press(GamepadButton.DpadDown);
                yield return Frames(2);
            }
            if (!OpcionActiva(panel,opcion)) { Stop("El mando no pudo señalar «"+opcion+"»"); yield break; }
            yield return Press(GamepadButton.South);
            yield return Frames(3);
        }

        IEnumerator ContinuarDesdeElTitulo()
        {
            var pause = FindAnyObjectByType<PauseMenuView>();
            if (!pause) { Stop("Falta la pausa en el Jardín"); yield break; }
            yield return Press(GamepadButton.Start);
            yield return Frames(3);
            if (!pause.IsOpen) { Stop("No se abrió la pausa con el mando"); yield break; }
            var panel = pause.GetComponent<UIDocument>().rootVisualElement.Q("pause");
            yield return ElegirEnPausa(panel,"Volver al título");
            if (blocked) yield break;
            if (!panel.Query<Label>().ToList().Any(l=>l.text=="¿Volver a la pantalla de título?"))
            { Stop("No apareció la confirmación de salida al título"); yield break; }
            yield return ElegirEnPausa(panel,"Volver al título");
            if (blocked) yield break;
            float timeout = Time.realtimeSinceStartup+12;
            while (Scene!="Inicio" && Time.realtimeSinceStartup<timeout) yield return null;
            if (Scene!="Inicio") { Stop("Volver al título dejó activa la escena "+Scene); yield break; }
            yield return Frames(6);
            var start = FindAnyObjectByType<GameStartView>();
            if (!Check(start && !GameState.Reached(Checked), "El título limpia la sesión antes de continuar")) {blocked=true;yield break;}
            var menu = start.GetComponent<UIDocument>().rootVisualElement.Q("start");
            if (!Check(OpcionActiva(menu,"Continuar"), "Inicio ofrece Continuar al encontrar la partida del Jardín"))
            {blocked=true; yield break;}
            yield return Photo("12-continuar-desde-inicio");
            yield return Press(GamepadButton.South);
            timeout=Time.realtimeSinceStartup+12;
            while (Scene!="JardinUltimo" && Time.realtimeSinceStartup<timeout) yield return null;
            if(Scene!="JardinUltimo") {Stop("La opción Continuar abrió "+Scene);yield break;}
            yield return Frames(8);
            Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay,5);
            Check(Reader.IsGameplay && director.Target==CameraDirector.Mode.Iso && Fountain && Fountain.ChalkVisible &&
                  Flat(Motor.transform.position-P(0,-4.4f)).magnitude<2,
                  "Continuar desde Inicio devuelve el control al pie de la fuente y conserva la tiza");
            ConservaLaPartida();
            yield return Photo("13-partida-continuada");
        }

    }
}
#endif
