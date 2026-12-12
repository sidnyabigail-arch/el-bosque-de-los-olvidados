#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>Prueba situada de C03–C04.02. Los traslados acortan distancias; el mando ejecuta las
    /// interacciones.</summary>
    public class LecturaLiraTest : SandboxSelfTest
    {
        static string output;
        CameraDirector director;
        DialogueRunner dialogue;
        protected override string Title => "Del molino al archivo";
        public static void Run(string directory)
        {
            output = directory;
            Directory.CreateDirectory(output);
            Launch<LecturaLiraTest>();
        }

        IEnumerator Photo(string name)
        {
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(output, name + ".png"));
            yield return Frames(2);
        }

        IEnumerator Use(Interactable target, float ground)
        {
            if (target is InspectionPoint read)
            {
                Teleport(read.ActorPosition, Quaternion.LookRotation(read.ActorForward).eulerAngles.y);
                yield return Wait(.4f);
                yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay, 4);
            }
            else
            {
                foreach (float yaw in new[] { 0f, 180f, 90f, -90f, 45f, -45f, 135f, -135f })
                {
                    Vector3 p = target.InteractionPoint - Quaternion.Euler(0, yaw, 0) * Vector3.forward * .68f;
                    p.y = ground;
                    Teleport(p, yaw);
                    yield return Wait(.32f);
                    yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay, 4);
                    if (Same(Interactor.Current, target))
                        break;
                }
            }
            Expect(Same(Interactor.Current, target),
                   "Interacción disponible · " + target.Prompt + " (en foco: " + Describe(Interactor.Current) + ")");
            if (Same(Interactor.Current, target))
                yield return Press(GamepadButton.South);
        }

        // TravelArrival puede recolocar al gato hasta que termina el cruce. Esperar también
        // el desbloqueo evita que el viaje al patio quede deshecho al acabar el fundido.
        bool FueraDelArchivo => (!director.Zone || director.Zone.ZoneId != "valdara.biblioteca.archivo")
            && !Motor.IsLocked && director.IsCameraSafe && Reader.IsGameplay;

        IEnumerator SalirDelArchivo(float suelo)
        {
            var salida = FindObjectsByType<LibraryPassage>().Single(x => x.PersistentId == "valdara.biblioteca.salida");
            yield return Use(salida, suelo);
            yield return WaitFor(() => FueraDelArchivo, TravelArrival.MaximumWait + 2f);
            Expect(FueraDelArchivo, "La salida de la biblioteca devuelve el mando en el exterior");
        }

        IEnumerator FilmPage()
        {
            string folder = Path.Combine(output, "paso-de-hoja");
            Directory.CreateDirectory(folder);
            var source = RenderTexture.GetTemporary(Screen.width, Screen.height);
            var small = RenderTexture.GetTemporary(800, Mathf.RoundToInt(800f * Screen.height / Screen.width));
            var image = new Texture2D(small.width, small.height, TextureFormat.RGB24, false);
            try
            {
                float start = Time.time;
                var next = start;
                for (int i = 0; i < 30 && Time.time - start < 1.35f;)
                {
                    yield return new WaitForEndOfFrame();
                    if (Time.time < next)
                        continue;
                    ScreenCapture.CaptureScreenshotIntoRenderTexture(source);
                    var old = RenderTexture.active;
                    try
                    {
                        Graphics.Blit(source, small);
                        RenderTexture.active = small;
                        image.ReadPixels(new Rect(0, 0, small.width, small.height), 0, 0);
                        image.Apply();
                    }
                    finally
                    {
                        RenderTexture.active = old;
                    }
                    File.WriteAllBytes(Path.Combine(folder, $"{i++:00}.jpg"), image.EncodeToJPG(90));
                    next = Time.time + .035f;
                }
            }
            finally
            {
                Destroy(image);
                RenderTexture.ReleaseTemporary(small);
                RenderTexture.ReleaseTemporary(source);
            }
        }

        IEnumerator FinishTalk()
        {
            for (int i = 0; i < 20 && dialogue.IsRunning; i++)
            {
                yield return Wait(.17f);
                yield return Press(GamepadButton.South);
            }
            yield return WaitFor(() => !dialogue.IsRunning && !Cutscene.AnyPlaying && !Cinematics.Playing, 5f);
            yield return Frames(4);
        }

        IEnumerator OpenBook(InspectionPoint spot)
        {
            yield return Use(spot, spot.ActorPosition.y);
            yield return WaitFor(() => director.Reading && director.Reading.Settled, 5);
            var hud = FindAnyObjectByType<HudView>().Root;
            Expect(director.Reading && director.Reading.Settled && hud.Q("inspection").ClassListContains("hidden") &&
                       !hud.Q("bookControls").ClassListContains("hidden"),
                   "Texto en las hojas con el panel lateral oculto · " + spot.Title);
        }

        IEnumerator CloseBook()
        {
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => director.Reading == null && Reader.IsGameplay && director.IsCameraSafe, 5);
            Expect(director.Reading == null, "El libro devuelve el mando y libera su malla");
        }

        protected override IEnumerator Checks()
        {
            director = View.GetComponent<CameraDirector>();
            dialogue = FindAnyObjectByType<DialogueRunner>();
            GameState.TryConsume("bienvenida_valdara");
            foreach (var film in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if (film.PlayWhen == "bienvenida_valdara")
                    film.Resolve();
            GameState.SetFlag("brumo_mapa");
            GameState.SetFlag("amanecer");
            GameState.TryConsume("valdara.molino.puerta");
            var door = FindObjectsByType<Door>().Single(x => x.PersistentId == "valdara.molino.puerta");
            Teleport(door.transform.position + Vector3.right * 2.1f, 90f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe, 4);
            Expect(ValdaraGuide.Current().Target == "valdara.molino.caja" && FindAnyObjectByType<MillMechanismSound>(),
                   "En el vestíbulo la guía señala la caja del mecanismo");
            GameState.SetFlag("valdara.molino.palanca");
            var reads = FindObjectsByType<InspectionPoint>(FindObjectsInactive.Include);
            var diary = reads.Single(x => x.PersistentId == "valdara.molino.diario");
            yield return OpenBook(diary);
            if (!director.Reading)
                yield break;
            yield return Photo("01-diario-abierto");
            yield return CloseBook();
            Expect(!diary.WasRead, "Cerrar el diario en el primer pliego conserva la pista y el golpe para después");
            yield return OpenBook(diary);
            var filmPage = StartCoroutine(FilmPage());
            yield return Wait(.22f);
            // Como en NotebookFieldTest, dirigir el teclado virtual a Game aunque el Editor
            // esté en segundo plano. La copia de ajustes vive solo durante esta pulsación.
            var original = InputSystem.settings;
            var temporal = Instantiate(original);
            temporal.hideFlags = HideFlags.HideAndDontSave;
            temporal.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            temporal.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            Keyboard keyboard = null;
            try
            {
                InputSystem.settings = temporal;
                keyboard = InputSystem.AddDevice<Keyboard>();
                InputSystem.EnableDevice(keyboard);
                yield return Frames(2);
                InputSystem.QueueStateEvent(keyboard, new KeyboardState(Key.RightArrow));
                yield return Frames(2);
                InputSystem.QueueStateEvent(keyboard, new KeyboardState());
                yield return Frames(2);
            }
            finally
            {
                if (keyboard != null && keyboard.added) InputSystem.RemoveDevice(keyboard);
                InputSystem.settings = original;
                Destroy(temporal);
            }
            yield return Wait(.12f);
            yield return Photo("02-hoja-en-movimiento");
            bool DiagramaLeido() => director.Reading && director.Reading.Spread == 1 &&
                director.Reading.Settled && director.Reading.ReadyToRecord;
            yield return WaitFor(DiagramaLeido, 3f);
            Expect(DiagramaLeido(), "La flecha derecha del teclado llega al diagrama del segundo pliego");
            yield return Photo("03-diagrama");
            yield return filmPage;
            yield return CloseBook();
            yield return Wait(2f);
            Expect(diary.WasRead, "El diagrama leído consume la primera lectura");
            GameState.TryConsume("valdara.molino.simbolos");
            var anchor = FindAnyObjectByType<ElBosque.Resonance.MillAnchor>();
            bool CortoTerminado(string id) =>
                GameState.IsConsumed(id) && !Cutscene.AnyPlaying && !Cinematics.Playing && Reader.IsGameplay;
            const string figura = "valdara.corto.figura_molino", refugio = "valdara.corto.ventana_refugio";
            yield return WaitFor(() => CortoTerminado(figura), 20f);
            Expect(CortoTerminado(figura), "La figura cruza el molino y el gato recupera el mando");
            if (!CortoTerminado(figura)) yield break;
            anchor.Resonate(null);
            yield return WaitFor(() => CortoTerminado(refugio), 30f);
            Expect(CortoTerminado(refugio), "La ventana del refugio termina antes de hablar con Mora");
            if (!CortoTerminado(refugio)) yield break;
            Expect(anchor.IsRestored && GameState.HasFlag("molino_restaurado"),
                   "La restauración real activa la copia de la placa y las voces");
            var patio = FindObjectsByType<Talker>().Single(t => t.Conversation && t.Conversation.name == "Mora_Placa");
            yield return Use(patio, patio.transform.position.y);
            Expect(dialogue.IsRunning && dialogue.CurrentLine.text.Contains("copia"), "Mora pide la copia ausente");
            yield return FinishTalk();
            Expect(!GameState.Reached("lira_espera") && !FindAnyObjectByType<EndCardView>().IsOpen,
                   "Sin placa no se adelanta el fin ni se convoca a Lira");
            var pickups = FindObjectsByType<Pickup>(FindObjectsInactive.Include);
            var plate = pickups.Single(x => x.PersistentId == "valdara.molino.copia_placa");
            yield return Use(plate, plate.transform.position.y - .04f);
            yield return Use(patio, patio.transform.position.y);
            yield return FinishTalk();
            Expect(GameState.HasFlag("lira_espera"), "Mora deriva a la biblioteca después de ver la copia");
            var lira = FindObjectsByType<Talker>().FirstOrDefault(t => t.DisplayName == "Lira");
            Expect(lira && lira.GetComponentInChildren<Animator>(), "Lira tiene modelo animado en su puesto");
            if (!lira)
                yield break;
            var entrance = FindObjectsByType<LibraryPassage>().Single(x => x.PersistentId == "valdara.biblioteca.entrada");
            yield return Use(entrance, entrance.InteractionPoint.y - .56f);
            yield return WaitFor(
                () => director.Zone && director.Zone.ZoneId == "valdara.biblioteca.archivo" && !Motor.IsLocked, 5);
            Expect(director.Zone && director.Zone.ZoneId == "valdara.biblioteca.archivo",
                   "La puerta del árbol lleva al archivo en tercera persona");
            yield return Use(lira, lira.transform.position.y);
            yield return Wait(1f);
            yield return Photo("04-lira");
            yield return FinishTalk();
            Expect(GameState.HasFlag("lira_placa"), "Lira reconoce la marca y ofrece el armario");
            var copy = pickups.Single(x => x.PersistentId == "valdara.biblioteca.copia_aislada");
            yield return Use(copy, lira.transform.position.y);
            Expect(GameState.Reached(copy.PersistentId) && Inventory.Count(copy.Item) == 1,
                   "La copia aislada se retira una vez");
            var table = reads.Single(x => x.PersistentId == "valdara.biblioteca.copias");
            yield return OpenBook(table);
            if (!director.Reading)
                yield break;
            yield return Press(GamepadButton.South);
            Expect(!GameState.Reached("biblioteca_cotejada/folio/0"), "Una coincidencia no cuenta como diferencia");
            yield return Press(GamepadButton.DpadDown);
            yield return Press(GamepadButton.South);
            yield return Photo("05-cotejo-elio");
            yield return CloseBook();
            var save = FindAnyObjectByType<SaveSystem>();
            save.RequestSave("Cotejo a medias");
            yield return WaitFor(() => !save.SavePending, 4);
            Expect(save.HasSave && save.Load(), "El guardado del cotejo se vuelve a cargar");
            yield return Frames(8);
            Rebind();
            director = View.GetComponent<CameraDirector>();
            dialogue = FindAnyObjectByType<DialogueRunner>();
            lira = FindObjectsByType<Talker>().Single(x => x.DisplayName == "Lira");
            table = FindObjectsByType<InspectionPoint>().Single(x => x.PersistentId == "valdara.biblioteca.copias");
            yield return OpenBook(table);
            Expect(GameState.Reached("biblioteca_cotejada/folio/0"), "Se conserva el cotejo al volver a abrir la mesa");
            yield return Press(GamepadButton.DpadRight);
            yield return Wait(.58f);
            yield return Press(GamepadButton.South);
            yield return Press(GamepadButton.DpadRight);
            yield return Wait(.58f);
            yield return Press(GamepadButton.DpadDown);
            yield return Press(GamepadButton.South);
            Expect(GameState.HasFlag("biblioteca_cotejada") &&
                       Notebook.Places.Count(x => x.Name.StartsWith("Biblioteca · ")) == 3,
                   "Elio, el sector este y la torre quedan anotados");
            yield return CloseBook();
            yield return Use(lira, lira.transform.position.y);
            yield return FinishTalk();
            Expect(GameState.HasFlag("biblioteca_concluida"), "La investigación termina al volver con Lira");
            var summary = FindAnyObjectByType<EndCardView>();
            Expect(!summary.IsOpen && Reader.IsGameplay, "El cotejo abre la búsqueda de envíos");
            ArchiveDrawer Slot(int i) => FindObjectsByType<ArchiveDrawer>().Single(d => d.PersistentId == ArchiveDrawer.Card(i));
            var wave = FindAnyObjectByType<ArchivePulse>();
            var labels = wave.GetComponentsInChildren<TextMesh>().Where(t=>t.name=="Destino").ToArray();
            string firstLabel = labels[0].text;
            string lastLabel = labels[2].text;
            yield return WaitFor(() => labels[0].text != firstLabel, 14);
            Expect(labels[0].text != firstLabel && labels[2].text == lastLabel,
                   "La pulsación cambia primero la etiqueta que alcanza");
            yield return WaitFor(() => labels[2].text != lastLabel, 5);
            Expect(labels[2].text != lastLabel, "La última etiqueta cambia al terminar el recorrido");
            float floor = lira.transform.position.y;
            yield return Use(Slot(2), floor);
            Expect(GameState.Reached(ArchiveDrawer.Card(2)) && !ArchiveDrawer.AllCards, "Se puede empezar por el estante III");
            yield return SalirDelArchivo(floor);
            if (!FueraDelArchivo) yield break;
            entrance = FindObjectsByType<LibraryPassage>().Single(x=>x.PersistentId=="valdara.biblioteca.entrada");
            yield return Use(entrance,entrance.InteractionPoint.y-.56f);
            yield return WaitFor(()=>director.Zone && director.Zone.ZoneId=="valdara.biblioteca.archivo" && !Motor.IsLocked,5);
            Expect(GameState.Reached(ArchiveDrawer.Card(2)) && !GameState.Reached(ArchiveDrawer.Card(0)), "Salir y regresar conserva la ficha separada");
            yield return Use(Slot(0),floor);
            yield return Use(Slot(1),floor);
            Expect(ArchiveDrawer.AllCards, "Tres fichas distintas quedan en la mesa");
            yield return OpenBook(table);
            if (!director.Reading) yield break;
            yield return Press(GamepadButton.South);
            yield return CloseBook();
            yield return Use(Slot(0),floor);
            Expect(!GameState.Reached(ArchiveDrawer.Marked), "Un envío equivocado no consume la ficha ni fija el estante");
            yield return OpenBook(table);
            yield return Press(GamepadButton.DpadRight);
            yield return Wait(.60f);
            yield return Photo("06-cinta-y-envio");
            yield return Press(GamepadButton.South);
            yield return CloseBook();
            yield return Use(Slot(2),floor);
            Expect(!GameState.Reached(ArchiveDrawer.Marked), "La signatura del tirador debe coincidir con la elegida");
            yield return Use(Slot(1),floor);
            Expect(GameState.Reached(ArchiveDrawer.Marked), "La ficha y el tirador II coinciden con la cinta");
            yield return Photo("07-estante-marcado");
            yield return OpenBook(table);
            yield return Press(GamepadButton.DpadLeft);
            yield return Wait(.6f);
            yield return Press(GamepadButton.South);
            Expect(ArchiveDrawer.Selected == ArchiveDrawer.Shelter, "Releer otro envío conserva la ficha del estante marcado");
            yield return CloseBook();
            save = FindAnyObjectByType<SaveSystem>();
            save.RequestSave("Envío marcado");
            yield return WaitFor(()=>!save.SavePending,4);
            Expect(save.HasSave && save.Load(), "Se recarga la partida con el estante marcado");
            yield return Frames(8);
            Rebind(); director=View.GetComponent<CameraDirector>(); dialogue=FindAnyObjectByType<DialogueRunner>();
            Expect(ArchiveDrawer.AllCards && ArchiveDrawer.Selected==1 && GameState.Reached(ArchiveDrawer.Marked),
                   "Fichas, selección y marca se recuperan de disco");
            var box=FindObjectsByType<ArchiveDrawer>().Single(d=>d.PersistentId=="valdara.biblioteca.fijar");
            yield return Use(box,floor);
            Expect(GameState.Reached(ArchiveDrawer.Sealed) && Notebook.Entries.Count(e=>e.Evidence.Id=="envio_refugio")==1,
                   "La caja guarda un único registro con procedencia");
            yield return SalirDelArchivo(floor);
            if (!FueraDelArchivo) yield break;
            patio=FindObjectsByType<Talker>().Single(t=>t.Conversation && t.Conversation.name=="Mora_Placa");
            yield return Use(patio,patio.transform.position.y);
            yield return WaitFor(() => dialogue.IsRunning, 3f);
            Expect(dialogue.IsRunning, "Mora recibe al gato en el patio del molino");
            if (!dialogue.IsRunning) yield break;
            yield return Wait(.65f);
            yield return Photo("08-recibo-de-mora");
            yield return FinishTalk();
            summary=FindAnyObjectByType<EndCardView>();
            Expect(GameState.Reached(ArchiveDrawer.Delivered) && !summary.IsOpen,
                   "Al entregar el recibo comienza la reunión de testigos en la plaza");
            Expect(!summary.IsOpen && Reader.IsGameplay, "Tras la entrega se puede seguir explorando");
            save=FindAnyObjectByType<SaveSystem>();
            save.RequestSave("Registro entregado");
            yield return WaitFor(()=>!save.SavePending,4);
            Expect(save.Load(),"Se puede cargar después de la entrega");
            yield return Frames(12);
            Expect(Notebook.Entries.Count(e=>e.Evidence.Id=="envio_refugio")==1 && GameState.Reached(ArchiveDrawer.Delivered)
                   && !FindAnyObjectByType<EndCardView>().IsOpen, "La prueba se recupera del catálogo y el resumen no se repite");
            Rebind();
            director = View.GetComponent<CameraDirector>(); dialogue = FindAnyObjectByType<DialogueRunner>();
            Expect(ValdaraGuide.Current().Target == PlazaTestigos.Table && !GameState.Reached(PlazaTestigos.Complete),
                   "La partida reanuda la invitación a la plaza con el recibo conservado");
        }
    }
}
#endif
