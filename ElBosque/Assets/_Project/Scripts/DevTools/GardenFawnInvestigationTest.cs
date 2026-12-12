#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using Fawn = ElBosque.Mission.GardenFawnInvestigation;

namespace ElBosque.DevTools
{
    /// <summary>Entra con un guardado situado después de las tres estelas; cada prueba se reúne desde los controles.</summary>
    public sealed class GardenFawnInvestigationTest : RecorridoConMandoTest
    {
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

        static string folder;
        static bool continuous, stoneFirst, visitLira;
        protected override string OutputFolder => folder;
        protected override string Title => "La niña de la fuente";
        static Fawn Investigation => FindAnyObjectByType<Fawn>();
        static bool Has(string mark) => GameState.Reached(mark);
        // El montaje deja el guijarro de la concha inactivo en su asiento. Al cargar,
        // se vuelven a localizar ambas piezas para no consultar la escena anterior.
        static Transform StoneAt(string id, string name)
        {
            var station = Spot(id);
            return station && station.transform.parent ? station.transform.parent.Find(name) : null;
        }
        static bool VisibleStone(Transform stone) => stone && stone.gameObject.activeInHierarchy &&
            stone.TryGetComponent<MeshRenderer>(out var surface) && surface.enabled &&
            stone.TryGetComponent<MeshFilter>(out var model) && model.sharedMesh;

        public static void Run(string output,bool afterSupports=false,bool pebbleFirst=false,bool tellLira=true)
        {
            folder = output;
            continuous = afterSupports;
            stoneFirst = pebbleFirst;
            visitLira = tellLira;
            Directory.CreateDirectory(output);
            Launch<GardenFawnInvestigationTest>();
        }
        protected override IEnumerator Checks()
        {
            Bind();
            if (SceneManager.GetActiveScene().name == GardenPassage.Garden && !Fawn.Available)
            {
                foreach (var id in new[]{Fawn.Fawn,Fawn.Pebble,Fawn.Cylinder,Fawn.Cabinet,Fawn.FamilyRecord})
                {
                    var station = Spot(id);
                    Check(station && station.GetAvailability(Interactor,out _) == Availability.Hidden,"Antes de las tres estelas la estación permanece oculta · "+id);
                }
                Check(!Has(Fawn.Classified),"Una partida anterior mantiene la clasificación pendiente");
                yield break;
            }
            if (!Check(SceneManager.GetActiveScene().name == GardenPassage.Garden && Fawn.Available &&
                       !new[]{Fawn.Watched,Fawn.Asked,Fawn.TookStone,Fawn.Placed,Fawn.Ignored,Fawn.Recorded,
                              Fawn.Compared,Fawn.Drawer,Fawn.FamilyRecord,Fawn.Classified,Fawn.ToldLira,Fawn.Conduit}.Any(Has),
                       "Guardado situado en el Jardín, después de C05.01 y antes de la primera observación")) yield break;
            yield return Reload("A la entrada, con las tres estelas examinadas");
            if (blocked) yield break;
            var before = new[]{"carta_nara","foto_alma_nara","cinta_pip","envio_refugio","cuaderno_enlazado","firma_campanera_nara"};
            if (!continuous && !Check(before.All(id=>Notebook.Entries.Any(e=>e.Evidence.Id==id)) &&
                       Notebook.Places.Any(p=>p.Name=="Mi anotación en el atril" && p.Note.Contains("Pip")) &&
                       FindAnyObjectByType<GardenFountainLoop>().ChalkVisible && Bag().Contains("cinta=1"),
                       "El guardado arranca con la carta, la foto, el cuaderno de Lira, la cinta, la anotación elegida y la tiza visible")) yield break;
            if (!Check(Fawn.GuideText==Fawn.Question && Fawn.Observations().Length==0,
                "La pregunta inicial deja la posición y las respuestas por descubrir")) yield break;
            if (GameSettings.ShowObjective)
            {
                yield return Wait(25.5f);
                if (!Check(Objective()==Fawn.NextHint,"Tras 24 s sin avanzar el HUD ofrece la pista precisa")) yield break;
            }
            bool overlay=GameSettings.ShowObjective;
            GameSettings.SetShowObjective(false);
            yield return Frames(3);
            var book=FindAnyObjectByType<NotebookView>();
            var page=FindAnyObjectByType<HudView>().Root;
            if (!Check(page.Q("objectiveNotice").resolvedStyle.display==DisplayStyle.None,
                "Ocultar el objetivo suprime la orientación automática")) yield break;
            yield return Press(GamepadButton.Select);
            yield return WaitFor(()=>book.IsOpen,2);
            for(int i=0;i<3 && book.Tab!=0;i++) yield return Press(GamepadButton.DpadRight);
            if (!Check(book.IsOpen && page.Q<Label>("notebookText").text==Fawn.Question &&
                page.Q<Label>("notebookMeta").text.Contains("Consultar"),"El cuaderno admite consultar una pista sin revelar las pruebas")) yield break;
            yield return Photo("00a-pregunta-del-cuaderno");
            yield return Press(GamepadButton.South);
            if (!Check(page.Q<Label>("notebookMeta").text.Contains("Precisar") &&
                       !page.Q<Label>("notebookMeta").text.Contains(Fawn.NextHint),
                "La primera consulta invita a observar sin revelar el punto de investigación")) yield break;
            yield return Press(GamepadButton.South);
            if (!Check(page.Q<Label>("notebookMeta").text==Fawn.NextHint && Fawn.Observations().Length==0,
                "Confirmar en Objetivo ofrece una pista sin acreditar observaciones")) yield break;
            yield return Photo("00b-pista-del-cuaderno");
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay,2);
            GameSettings.SetShowObjective(overlay);
            if(continuous && Motor.transform.position.z>6)
            {
                yield return Route("De la última estela al camino sur",P(1.8f,9.18f),P(1.8f,7.08f),
                    P(3.05f,4.55f),P(4.3f,.95f),P(3.65f,-3.05f),P(.2f,-5.2f),P(-1.15f,-6.4f));
                if (blocked) yield break;
            }
            string bag = Bag();
            bool chalk = Has(GardenFountainLoop.Confirmed);
            var previousEvidence = Notebook.Entries.Select(e=>(e.Evidence.Id, e.Where)).ToArray();
            var previousPlaces = Notebook.Places.Select(p=>(p.Name,p.Note)).ToArray();
            bool PreservesCampaign() => Bag()==bag && previousEvidence.All(old=>Notebook.Entries.Any(e=>e.Evidence.Id==old.Id && e.Where==old.Where)) &&
                                      previousPlaces.All(old=>Notebook.Places.Any(p=>p.Name==old.Name && p.Note==old.Note));

            // Primera visita al armario en orden libre. Un vistazo a la tapa no acredita el accidente.
            yield return Route("Salir del arco sur y tomar el camino de la alcoba oeste",
                P(-1.65f,-10.4f),P(-1.15f,-6.4f),P(-3.90f,-6.10f),P(-4.50f,-5.90f));
            if (blocked) yield break;
            yield return Use(Spot(Fawn.Cabinet));
            if (blocked) yield break;
            yield return Use(Spot(Fawn.FamilyRecord));
            yield return WaitFor(()=>Inspecting && director.Reading && director.Reading.Settled,4);
            if (!Check(Inspecting && director.Reading && director.Reading.Spread==0,"El primer pliego muestra el accidente y el testimonio de la madre")) yield break;
            yield return Photo("01-accidente-y-procedencia");
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay,4);
            if (!Check(Has(Fawn.Drawer) && !Has(Fawn.FamilyRecord) && !Has(Fawn.Classified),"Abrir y cerrar el primer pliego deja la prueba pendiente")) yield break;
            yield return Use(Spot(Fawn.FamilyRecord));
            yield return WaitFor(()=>director.Reading && director.Reading.Settled,4);
            yield return Press(GamepadButton.DpadRight);
            yield return WaitFor(()=>director.Reading && director.Reading.ReadyToRecord,4);
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay,4);
            if (!Check(Has(Fawn.FamilyRecord) && !Fawn.HasProofs,"La familia queda registrada sin prejuzgar a la figura")) yield break;
            yield return Reload("Solo el registro del armario");
            if (blocked) yield break;
            if (!Check(Has(Fawn.FamilyRecord) && !Has(Fawn.Classified),"El guardado conserva el legajo en orden libre")) yield break;

            // Salir físicamente antes del final impide acreditar el gesto.
            yield return Use(Spot(Fawn.Fawn));
            yield return Route("Alejarse de la concha antes de cerrar la vuelta", P(-2.35f,-5.7f),P(-1.5f,-7.1f));
            if (blocked) yield break;
            yield return Wait(5.1f);
            if (!Check(!Investigation.Busy && !Has(Fawn.Watched),"Una vuelta fuera de alcance queda pendiente")) yield break;
            yield return Observe(Fawn.Fawn, Fawn.Watched);
            if(blocked) yield break;
            if (!stoneFirst) yield return Observe(Fawn.Fawn, Fawn.Asked);
            if(blocked) yield break;
            var rimStone = StoneAt(Fawn.Fawn, "Guijarro dejado por el gato");
            var looseStone = StoneAt(Fawn.Pebble, "Guijarro azul sobre el banco");
            if (!Check(rimStone && !rimStone.gameObject.activeSelf && VisibleStone(looseStone),
                "Antes de recogerlo, el guijarro está en el banco y la concha está vacía")) yield break;
            Vector3 seat = rimStone.localPosition;
            bool Seated() => VisibleStone(rimStone) && Vector3.Distance(rimStone.localPosition, seat) < .001f &&
                             looseStone && !looseStone.gameObject.activeInHierarchy;
            yield return Use(Spot(Fawn.Pebble));
            if(blocked) yield break;
            yield return Use(Spot(Fawn.Fawn));
            if(blocked) yield break;
            yield return Press(GamepadButton.Start);
            yield return WaitFor(()=>Reader.IsPaused,2);
            Check(Reader.IsPaused && Has(Fawn.Placed) && !Has(Fawn.Ignored),"El guijarro queda colocado antes de dar por observada la respuesta");
            var water = FindAnyObjectByType<GardenFountainLoop>();
            float phase = water.Phase;
            yield return new WaitForSecondsRealtime(.45f);
            Check(Mathf.Abs(phase-water.Phase)<.005f && !Has(Fawn.Ignored),"Pausa inmoviliza la observación de la figura");
            yield return Press(GamepadButton.Start);
            yield return WaitFor(()=>Reader.IsGameplay,3);
            yield return WaitFor(()=>Seated() || Has(Fawn.Ignored),3);
            if (!Check(Seated() && Investigation.Busy && Has(Fawn.Placed) && !Has(Fawn.Ignored),
                "El guijarro llega a su asiento en la concha antes de completar la observación")) yield break;
            yield return WaitFor(()=>Has(Fawn.Ignored),12);
            if (!Check(Has(Fawn.Ignored) && Investigation.StoneOnRim && Seated(),"La figura cumplió la misma secuencia con el objeto presente")) yield break;
            if (stoneFirst)
            {
                if (!Check(!Has(Fawn.Asked),"El guijarro se ensaya antes de la pregunta")) yield break;
                yield return Observe(Fawn.Fawn,Fawn.Asked);
                if(blocked) yield break;
            }
            if (!Check(Fawn.Observations().Contains("bufanda") && Fawn.Observations().Contains("guijarro"),
                "El cuaderno conserva ambas observaciones en el orden elegido")) yield break;
            yield return Photo("02-guijarro-en-la-fuente");
            yield return Observe(Fawn.Cylinder, Fawn.Recorded);
            if(blocked) yield break;
            if (!Check(!Has(Fawn.Compared) && !Has(Fawn.Classified),"Grabar conserva una vuelta sin acreditarla como cotejada")) yield break;
            yield return Reload("Cilindro grabado antes de reproducir");
            if(blocked) yield break;
            rimStone = StoneAt(Fawn.Fawn, "Guijarro dejado por el gato");
            looseStone = StoneAt(Fawn.Pebble, "Guijarro azul sobre el banco");
            if (!Check(Has(Fawn.Recorded) && !Has(Fawn.Compared) && Investigation.StoneOnRim,"Carga restaura la grabación y el guijarro")) yield break;
            if (!Check(Seated() && Has(Fawn.Placed) && Has(Fawn.Ignored),
                "Tras cargar, el guijarro sigue en el asiento inicial de la concha y el banco está vacío")) yield break;
            yield return Use(Spot(Fawn.Cylinder));
            if (blocked) yield break;
            var current = Investigation;
            water = FindAnyObjectByType<GardenFountainLoop>();
            yield return WaitFor(()=>current.Busy && current.LastCopyBeat == 0 && current.LastLiveBeat == 0,10);
            if (!Check(current.Busy && current.LastCopyBeat == 0 && current.LastLiveBeat == 0,"Ha comenzado la reproducción desde la primera gota")) yield break;
            yield return CapturePlayback(current,water);
            if (blocked) yield break;
            yield return WaitFor(()=>Has(Fawn.Compared),8);
            if (!Check(Fawn.HasProofs && !Has(Fawn.Classified),"Todas las pruebas habilitan la anotación, que aún requiere la acción del gato")) yield break;
            yield return Use(Spot(Fawn.Cylinder));
            if (blocked) yield break;
            yield return Reload("Eco anotado en el cuaderno");
            if (blocked) yield break;
            Check(Has(Fawn.Classified) && Fawn.GuideTarget == Fawn.Support && Fawn.GuideText.Contains("gotas"),"El objetivo señala la estela oriental tras la recarga");
            Check(Notebook.Entries.Any(e=>e.Evidence.Id=="jardin_prueba_eco") && Notebook.Entries.Any(e=>e.Evidence.Id=="jardin_registro_familia"),"El catálogo restituyó ambas pruebas con su procedencia");
            Check(Has(GardenFountainLoop.Confirmed)==chalk && PreservesCampaign(),"La carga conserva tiza, inventario y pruebas anteriores");
            yield return ConclusionInNotebook();
            if (blocked) yield break;
            yield return Route("Del cilindro al relieve oriental",P(3.65f,-3.05f),P(4.3f,.95f),P(3.05f,4.55f),P(1.8f,7.08f),P(1.8f,9.18f));
            if (blocked) yield break;
            var drops = Spot(Fawn.Support);
            if (!Check(drops && drops.Prompt == "Volver a mirar las tres gotas" &&
                       Fawn.GuideText.StartsWith("Vuelve a mirar") && Fawn.GuideText.Contains("raíces") &&
                       Fawn.GuideText.Contains("liberar a la niña"),
                       "La guía indica volver a mirar para seguir las raíces y la estela ofrece esa relectura con A")) yield break;
            yield return Use(drops);
            if (blocked) yield break;
            var toast = FindAnyObjectByType<HudView>().Root.Q<Label>("toast");
            bool ConduitInNotebook() => Notebook.Places.Any(p=>p.Note.IndexOf("invernadero",System.StringComparison.OrdinalIgnoreCase)>=0);
            if (!Check(Has(Fawn.Conduit) && toast!=null && toast.text.Contains("invernadero") && ConduitInNotebook() &&
                       Fawn.GuideTarget==GardenGreenhouse.Entrance && Notebook.Objective.Contains("invernadero"),
                       "La relectura revela el conducto y permite seguir hasta el invernadero o visitar a Lira")) yield break;
            yield return WaitFor(() => Cutscene.AnyPlaying, 4);
            if (!Check(Cutscene.AnyPlaying, "La primera relectura presenta la entrada exterior del invernadero")) yield break;
            yield return WaitFor(() => !Cutscene.AnyPlaying && Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 7);
            if (!Check(!Cutscene.AnyPlaying && Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked &&
                GameState.IsConsumed(GardenRootSupport.ConduitFilm), "El plano termina solo y devuelve cámara y mando")) yield break;
            yield return Reload("Entrada del invernadero reconocida");
            if (blocked || !Check(Has(Fawn.Conduit) && GameState.IsConsumed(GardenRootSupport.ConduitFilm) &&
                !Cutscene.AnyPlaying && Fawn.GuideTarget == GardenGreenhouse.Entrance,
                "Al cargar se conserva el acceso y el corto de la puerta sigue consumido")) yield break;
            if (!visitLira) yield break;
            string library = "Valdara";
            yield return Route("Bajar de la terraza y regresar por el arco sur",P(1.8f,9.18f),P(1.8f,7.08f),P(3.05f,4.55f),P(4.3f,.95f),P(3.65f,-3.05f),P(.2f,-5.2f),P(-1.15f,-6.4f),P(-1.65f,-10.4f),P(-1.55f,-14.48f));
            if (blocked) yield break;
            yield return Use(Spot(GardenPassage.Sign));
            yield return WaitFor(()=>SceneManager.GetActiveScene().name == library,12);
            if (!Check(SceneManager.GetActiveScene().name == library,"El poste devuelve al gato y las pruebas a Valdara")) yield break;
            yield return Frames(5);
            Bind();
            // La vuelta llega bajo el arco del claro; la biblioteca está subiendo la escalera.
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked,6);
            yield return EntrarEnLaBiblioteca();
            if (blocked) yield break;
            bool InLibrary() => Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked && director.Zone && director.Zone.ZoneId=="valdara.biblioteca.archivo";
            yield return WaitFor(InLibrary,6);
            if (!Check(InLibrary() && PreservesCampaign(),"El gato recupera el mando en el archivo de Lira con la carta y su anotación personal")) yield break;
            yield return Use(Npc("Lira_DosCopias"));
            if (blocked) yield break;
            yield return WaitFor(()=>talk.IsRunning,3);
            spoken.Clear();
            while (talk.IsRunning && talk.Speaker!="Lira" && !talk.ShowingChoices && spoken.Count<6)
            {
                spoken.Add(talk.CurrentLine.text);
                Log(talk.Speaker+" · "+talk.CurrentLine.text);
                yield return Press(GamepadButton.South);
                yield return Wait(.15f);
            }
            if (!Check(talk.IsRunning && talk.Speaker=="Lira" && talk.CurrentLine.text.Contains("tres gotas") && talk.CurrentLine.text.Contains("conducto"),
                       "Lira reconoce el conducto de la estela en su diálogo")) yield break;
            yield return Photo("05-lira-en-la-biblioteca");
            yield return Lines();
            if (!Check(Has(Fawn.ToldLira) && spoken.Any(line=>line.Contains("guijarro")) && spoken.Any(line=>line.Contains("tres gotas")),"Lira recibe la conclusión y reconoce el sello oriental en voz del diálogo")) yield break;
            yield return Reload("Tras contarle a Lira qué obliga a repetir la espera");
            if (blocked) yield break;
            Check(Fawn.TryLibraryGuide(out _,out string destination) && destination == "valdara.biblioteca.salida","La guía manda salir por la puerta hacia el arco");
            yield return SalirDeLaBiblioteca();
            if (blocked) yield break;
            yield return Use(Spot(GardenPassage.Map));
            yield return WaitFor(()=>SceneManager.GetActiveScene().name == GardenPassage.Garden,12);
            if (!Check(SceneManager.GetActiveScene().name == GardenPassage.Garden,"El arco permite volver al Jardín")) yield break;
            yield return Frames(5);
            Bind();
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked,6);
            Check(Reader.IsGameplay && !Motor.IsLocked && PreservesCampaign() && Investigation.StoneOnRim &&
                  Has(Fawn.Classified) && Has(Fawn.ToldLira) && Has(Fawn.Conduit) && ConduitInNotebook() &&
                  Fawn.GuideTarget==GardenGreenhouse.Entrance && Notebook.Objective.Contains("invernadero") &&
                  (!GameSettings.ShowObjective || Objective().Contains("invernadero")),
                  "El viaje conserva las pruebas y la nota del conducto. El invernadero queda como destino, sin flecha hacia una estela ya leída");
        }
        IEnumerator ConclusionInNotebook()
        {
            var notebook=FindAnyObjectByType<NotebookView>();
            var hud=notebook.GetComponent<UIDocument>().rootVisualElement;
            yield return Press(GamepadButton.Select);
            yield return WaitFor(()=>notebook.IsOpen,2);
            if (!notebook.IsOpen) { Stop("El botón del cuaderno no abrió la anotación"); yield break; }
            if (notebook.Tab==0) yield return Press(GamepadButton.DpadRight);
            var title=hud.Q<Label>("notebookTitle");
            for (int i=0;i<Notebook.Entries.Count && title.text!="La niña de la fuente";i++)
            {
                yield return Frames(3);
                yield return Press(GamepadButton.DpadUp);
            }
            if (notebook.Tab!=1 || title.text!="La niña de la fuente" ||
                !hud.Q<Label>("notebookText").text.Contains("guijarro") ||
                !hud.Q<Label>("notebookMeta").text.Contains("Cilindro"))
            { Stop("El cuaderno no expuso la conclusión y su procedencia"); yield break; }
            yield return Photo("04-eco-clasificado");
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay && !notebook.IsOpen,3);
            if (!Reader.IsGameplay || notebook.IsOpen) Stop("Cerrar el cuaderno no devolvió el control");
        }

        IEnumerator CapturePlayback(Fawn current,GardenFountainLoop water)
        {
            string[] names={"03a-espera","03b-inclinacion","03c-giro-y-frase"};
            float[] open={.35f,1.88f,3.32f}, close={1.12f,2.52f,3.98f};
            string dir=Path.Combine(OutputFolder,"fotogramas");
            if (!Application.isBatchMode) Directory.CreateDirectory(dir);
            int cycle=water.Cycles, frame=0, next=0;
            float original=Time.captureDeltaTime;
            var csv=new System.Text.StringBuilder("archivo;vuelta;fase;gesto;gesto_copia\n");
            var end=new WaitForEndOfFrame();
            try
            {
                Time.captureDeltaTime=.10f;
                while (water.Cycles==cycle && current.Busy)
                {
                    yield return Application.isBatchMode ? null : end;
                    if (water.Cycles!=cycle || !current.Busy) break;
                    float phase=water.Phase;
                    string filename=$"vuelta-{frame:000}.jpg";
                    var texture=Application.isBatchMode ? null : ScreenCapture.CaptureScreenshotAsTexture();
                    try
                    {
                        if (texture) File.WriteAllBytes(Path.Combine(dir,filename),texture.EncodeToJPG(86));
                        csv.AppendLine(System.FormattableString.Invariant($"{filename};{cycle};{phase:F4};{current.LastLiveBeat};{current.LastCopyBeat}"));
                        if (next<names.Length && phase>=open[next] && phase<=close[next] &&
                            current.LastLiveBeat==next && current.LastCopyBeat==next)
                        {
                            if (texture) File.WriteAllBytes(Path.Combine(OutputFolder,names[next]+".png"),texture.EncodeToPNG());
                            Check(true,$"Figura y copia · {names[next]} · vuelta {cycle} · fase {phase:F2} s");
                            next++;
                        }
                    }
                    finally { Destroy(texture); }
                    frame++;
                }
            }
            finally
            {
                Time.captureDeltaTime=original;
                if (!Application.isBatchMode) File.WriteAllText(Path.Combine(dir,"tiempos.csv"),csv.ToString());
            }
            if (next!=names.Length) Stop("La misma reproducción no ofreció los tres encuadres asentados");
        }
        IEnumerator Observe(string station,string result)
        {
            yield return Use(Spot(station));
            if (blocked) yield break;
            yield return WaitFor(()=>Has(result),12);
            if (!Has(result)) Stop("No terminó la vuelta · " + result);
            else Check(true,"Vuelta completa con mando · " + result);
        }
    }
}
#endif
