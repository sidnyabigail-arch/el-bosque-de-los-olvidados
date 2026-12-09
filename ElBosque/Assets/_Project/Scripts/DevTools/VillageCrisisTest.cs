#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Regiones.Cumbres;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using Act = ElBosque.Mission.VillageCrisisStation.Action;

namespace ElBosque.DevTools
{
    public sealed class VillageCrisisTest : RecorridoConMandoTest
    {
        static string folder, stage;
        static bool continuous;
        protected override string OutputFolder => folder;
        protected override string Title => "La defensa de los vivos";
        VillageCrisis Story => FindAnyObjectByType<VillageCrisis>();
        public static void Run(string destination, string section, bool real = false)
        {
            folder = destination;
            stage = section;
            continuous = real;
            Directory.CreateDirectory(folder);
            Launch<VillageCrisisTest>();
        }
        static bool Has(string key) => GameState.Reached(key);
        VillageCrisisStation S(Act a, int i = 0) => Spot(VillageCrisis.Id(a, i)) as VillageCrisisStation;
        IEnumerator Near(Interactable target, Vector3 offset = default)
        {
            if (!target)
            {
                Stop("Falta el puesto esperado");
                yield break;
            }
            if (continuous)
                yield break;
            Vector3 handle = target.InteractionPoint;
            Vector3 delta = offset == default ? Vector3.back : offset;
            Vector3 feet = handle + delta * .85f;
            if (target is InspectionPoint inspect)
                feet = inspect.ActorPosition;
            else if (Physics.Raycast(feet + Vector3.up * 2, Vector3.down, out RaycastHit ground, 5, ~0,
                                     QueryTriggerInteraction.Ignore))
                feet.y = ground.point.y + .035f;
            else
                feet.y = handle.y - .52f;
            Teleport(feet, Quaternion.LookRotation(-delta).eulerAngles.y);
            yield return Wait(.36f);
            yield return WaitFor(() => director.IsCameraSafe, 5);
        }
        IEnumerator Action(Act a, int i = 0, bool read = true)
        {
            var spot = S(a, i);
            yield return Near(spot);
            if (blocked)
                yield break;
            yield return Use(spot);
            if (blocked)
                yield break;
            if (spot.HoldSeconds > 0)
            {
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South), spot.HoldSeconds + .25f);
                yield return Wait(.09f);
            }
            if (read)
            {
                yield return Lines();
                yield return Wait(.22f);
                if (talk.IsRunning && !talk.ShowingChoices)
                {
                    string films = string.Join(", ", FindObjectsByType<Cutscene>().Where(c => c.IsPlaying).Select(c => c.name));
                    Stop("Diálogo sin avanzar · " + talk.Speaker + " · " + Reader.Context + " · cámara " + director.Target +
                         " · película " + films + " · línea " + talk.CurrentLine?.text);
                }
            }
        }
        IEnumerator Answer(int number)
        {
            yield return Choose("respuesta_" + number);
            if (blocked)
                yield break;
            yield return Wait(.16f);
            yield return Lines();
            yield return Wait(.18f);
        }
        IEnumerator LoadPredecessor()
        {
            if ((stage == "llegada" || stage == "recepcion") && continuous && !Has(VillageCrisis.StartFlag))
            {
                if (!Check(Has(NaraTower.Returned) && !Has(VillageCrisis.StartFlag),
                           "La ruta del mirador se conserva y las despedidas no han comenzado"))
                    yield break;
                // El relato opcional de la galería se abre al quedarse quieto junto a Nara.
                // Tras cargar el mirador también podemos oírlo aquí, antes de salir andando.
                yield return Wait(2.5f);
                if (talk.IsRunning)
                {
                    Log("Conversación al volver al juego · " + talk.Speaker);
                    yield return Lines();
                    yield return WaitFor(() => Reader.IsGameplay && !Motor.IsLocked && !director.CinematicActive, 5);
                }
                var post = Spot("cumbres.paso_a_valdara");
                yield return Use(post);
                if (blocked)
                    yield break;
                yield return WaitFor(() => Has(VillageCrisis.StartFlag) && FindAnyObjectByType<VillageCrisis>(), 16);
                Bind();
            }
            if (!continuous)
            {
                foreach (string f in new[] { "llegada_plaza", "bienvenida_valdara", "amanecer", "protagonista_registrado",
                                             "nara_rutas_leidas", NaraTower.Returned, NaraTower.Farewell, GardenGuardian.Change,
                                             SwampInvestigation.Memory, VillageCrisis.StartFlag })
                    GameState.SetFlag(f);
                if (stage == "puentes" || stage == "abrazadera" || stage == "plaza")
                {
                    for (int j = 0; j < 4; j++)
                        GameState.SetFlag("valdara_despedida_" + j);
                    foreach (var f in new[] { VillageCrisis.DayFault, VillageCrisis.RestoredName, VillageCrisis.ChoseToStay,
                                              VillageCrisis.Defence })
                        GameState.SetFlag(f);
                }
                if (stage == "plaza")
                {
                    foreach (var f in new[] { VillageCrisis.Ready, VillageCrisis.Moved(0), VillageCrisis.Moved(1),
                                              VillageCrisis.Safe(0), VillageCrisis.Safe(1), VillageCrisis.Lamp(0),
                                              VillageCrisis.Lamp(1) })
                        GameState.SetFlag(f);
                }
                yield return Wait(.3f);
            }
        }
        protected override IEnumerator Checks()
        {
            Bind();
            yield return LoadPredecessor();
            if (blocked)
                yield break;
            if (!Check(Story && Has(VillageCrisis.StartFlag), "La escena reconoce la llegada desde el mirador"))
                yield break;
            if (stage == "recepcion")
            {
                Check(!Has(VillageCrisis.DayFault) && !Has(VillageCrisis.Defence) && S(Act.Goodbye, 0) != null,
                      "El regreso deja las cuatro despedidas por descubrir y conserva el camino abierto");
                var back = Spot(VillageCrisis.FromPeaks);
                var well = Spot(VillageCrisis.ToUnderground);
                yield return WaitFor(() => Reader.IsGameplay && !Motor.IsLocked && director.IsCameraSafe &&
                                           back.GetAvailability(Interactor, out _) == Availability.Ready,
                                     8);
                var backState = back.GetAvailability(Interactor, out var reason);
                var wellState = well.GetAvailability(Interactor, out _);
                Check(backState == Availability.Ready && wellState == Availability.Hidden,
                      "Desde el cruce se puede volver a Cumbres; aún no se baja al pozo · " + backState + " / " + wellState + " " +
                          reason + " · mando " + Reader.Context + ", cámara " + director.Target + ", plano " +
                          director.CinematicActive + ", voz " + talk.Speaker);
                yield return Reload("Regreso desde el mirador al cruce de Valdara");
                Check(Has(VillageCrisis.StartFlag) && !Has(VillageCrisis.Defence),
                      "El guardado conserva el punto de regreso sin adelantar los preparativos");
            }
            else if (stage == "llegada")
                yield return Goodbyes();
            else if (stage == "puentes" || stage == "abrazadera")
                yield return Bridges();
            else if (stage == "plaza")
                yield return House();
            else if (stage == "copa")
                yield return BridgeCrown();
        }

        IEnumerator BridgeCrown()
        {
            yield return Wait(.65f);
            var center=Motor.transform.position+Vector3.up*.45f;
            var ray=View.ViewportPointToRay(View.WorldToViewportPoint(center));
            float distance=Vector3.Distance(ray.origin,center);
            Log("Lente "+View.transform.position+" · gato "+center+" · rayos "+ElBosque.Rendering.GhostFeature.Quality);
            foreach(var renderer in FindObjectsByType<MeshRenderer>().Where(r=>r.enabled && r.bounds.IntersectRay(ray,out float z) && z < distance)
                    .OrderBy(r=>Vector3.Distance(r.bounds.center,center)).Take(25))
            {
                var group=renderer.GetComponentInParent<IsoOccluder>();
                Log("Ante la cámara · "+renderer.name+" · "+renderer.bounds.center+" · "+
                    string.Join("/",renderer.sharedMaterials.Select(m=>m?m.name:"vacío"))+" · "+
                    (group? group.name+" "+group.transform.position+" copa "+group.OpacityOfCrown+" cuerpo "+group.OpacityOfBody:"sin oclusor"));
            }
            yield return Photo("01-copa-en-el-puente");
            Check(director.Target==CameraDirector.Mode.Iso && VillageCrisis.BothRoads,"La cámara recupera el puente sur de la partida jugada");
            yield return Route("Salir del puente por el trazado de regreso",P(-4,-22),P(-3.3f,-18.4f),P(-3.2f,-14.3f));
            yield return Wait(.65f);
            yield return Photo("02-al-alejarse-del-puente");
        }

        IEnumerator Goodbyes()
        {
            if (!Check(!Has(VillageCrisis.DayFault) && !Has(VillageCrisis.Defence), "Las cuatro visitas preceden a la crisis"))
                yield break;
            for (int i = 0; i < 4; i++)
            {
                if (continuous)
                {
                    if (i == 0)
                        yield return Route("Del cruce a la cartógrafa", P(-3.5f, -17.4f), P(-2.9f, -13.8f), P(-1.45f, -9.0f),
                                           P(3.0f, -5.2f), P(6.6f, -2.7f));
                    else if (i == 1)
                        yield return Route("A la carpintería por el borde sur del pozo", P(4.2f, -4.2f), P(.55f, -5.3f),
                                           P(-4.6f, -5.0f), P(-9.8f, -2.5f), P(-13.4f, 2.4f), P(-15.4f, 4.0f));
                    else if (i == 2)
                    {
                        yield return Route("De la carpintería a la biblioteca", P(-15.4f, 3.1f), P(-13.2f, 2.4f), P(-9, 1.1f),
                                           P(-7, 4.8f), P(-6.3f, 6.6f), P(-9.6f, 12), P(-12.6f, 17.5f), P(-14.6f, 23),
                                           P(-18.2f, 25.1f), P(-22.6f, 26.4f), P(-26.4f, 27.2f), P(-30f, 29), P(-33.2f, 30.7f),
                                           P(-37f, 31.4f), P(-41.5f, 33.2f));
                        var entry = Spot("valdara.biblioteca.entrada");
                        foreach (float approach in new[] { -5.45f, -2.75f, -1f })
                            yield return Travel(entry.transform.TransformPoint(new Vector3(0, 0, approach)), .59f);
                        yield return Use(entry);
                        yield return Wait(1.3f);
                    }
                    else
                    {
                        yield return Use(Spot("valdara.biblioteca.salida"));
                        yield return Wait(1.3f);
                        yield return Route("Del archivo al taller de Timo", P(-41.5f, 33.2f), P(-37f, 31.4f), P(-33.2f, 30.7f),
                                           P(-30f, 29), P(-26.4f, 27.2f), P(-22.6f, 26.4f), P(-18.2f, 25.1f), P(-14.6f, 23),
                                           P(-12.6f, 17.5f), P(-9.6f, 12), P(-6.3f, 6.6f), P(-3.8f, 8.2f), P(2.8f, 8.2f),
                                           P(6.3f, 6.6f), P(10f, 11f), P(13.4f, 16.8f), P(16.8f, 22f));
                    }
                    if (blocked)
                        yield break;
                }
                yield return Action(Act.Goodbye, i);
                if (blocked)
                    yield break;
                if (!Check(Has("valdara_despedida_" + i), "El cuaderno registra la despedida de " + VillageCrisis.Neighbours[i]))
                    yield break;
            }
            if (!Check(Notebook.Places.Any(p => p.Name == VillageCrisis.WorkshopPage),
                       "La firma está ya en el registro antes de que falle la memoria"))
                yield break;
            if (continuous)
                yield return Route("Del taller a la alarma de la plaza", P(14.8f, 23.9f), P(12.4f, 18.4f), P(10.7f, 12.4f),
                                   P(7.6f, 7.4f), P(5.6f, 3.6f));
            yield return Action(Act.Detector);
            if (blocked)
                yield break;
            yield return Reload("Las raíces de día y el aviso del detector");
            if (blocked || !Check(Has(VillageCrisis.DayFault) && !Has(VillageCrisis.RestoredName),
                                  "La carga conserva el aviso sin resolver el nombre"))
                yield break;
            yield return Action(Act.Name);
            if (blocked)
                yield break;
            if (!Check(!Has(VillageCrisis.RestoredName),
                       "La vecina invita a consultar la página, sin avanzar por hablar dos veces"))
                yield break;
            var notebook = FindAnyObjectByType<NotebookView>();
            yield return Press(GamepadButton.Select);
            yield return WaitFor(() => notebook.IsOpen, 2);
            for (int j = 0; j < 3 && notebook.Tab != 2; j++)
                yield return Press(GamepadButton.DpadRight);
            for (int j = 0; j < Notebook.Places.Count && notebook.OpenPlaceName != VillageCrisis.WorkshopPage; j++)
                yield return Press(GamepadButton.DpadDown);
            if (!Check(notebook.OpenPlaceName == VillageCrisis.WorkshopPage, "Se lee la firma de Ciro en el cuaderno con el mando"))
                yield break;
            yield return Photo("01-la-firma");
            yield return Press(GamepadButton.East);
            yield return Wait(.18f);
            yield return Action(Act.Name, 0, false);
            yield return Answer(0);
            if (blocked || !Check(!Has(VillageCrisis.RestoredName) && spoken.Exists(s => s.Contains("no dice quién")),
                                  "El mapa explica su error y permite volver a cotejar"))
                yield break;
            yield return Action(Act.Name, 0, false);
            yield return Answer(1);
            if (blocked || !Check(Has(VillageCrisis.RestoredName), "La firma recupera el nombre del aprendiz"))
                yield break;
            if (continuous)
                yield return Route("A la salida del sur", P(5.4f, -2.6f), P(3.5f, -5.5f), P(-1.45f, -9), P(-2.8f, -14.3f),
                                   P(-3.3f, -19.2f));
            yield return Action(Act.Nara);
            if (blocked || !Check(Has(VillageCrisis.ChoseToStay) && !Has(VillageCrisis.Defence),
                                  "Nara deja el camino abierto y no teletransporta a la plaza"))
                yield break;
            yield return Route("Caminar por voluntad propia hasta la plaza", P(-3.3f, -18.4f), P(-3.2f, -14.3f), P(-2.8f, -10.5f),
                               P(0, -8.4f), P(2.3f, -5.62f));
            if (blocked)
                yield break;
            yield return Use(S(Act.Return));
            yield return Lines();
            yield return Wait(.18f);
            Check(Has(VillageCrisis.Defence), "La preparación se habilita al llegar a pie");
        }
        IEnumerator UsePositionForClamp()
        {
            var point = S(Act.RepairLamp).InteractionPoint;
            yield return Travel(new Vector3(point.x, Motor.transform.position.y, point.z - .64f), .22f, null, false);
            yield return Hold(StickFor(Flat(point - Motor.transform.position)), .09f);
        }
        IEnumerator Bridges()
        {
            yield return Action(Act.LampPlan, 0, false);
            yield return Answer(0);
            var bagBefore = Bag();
            if (!Check(Story.ClampAngle > 35 && !Has(VillageCrisis.RepairedLamp),
                       "El farol del primer reparto tiene el fleje visiblemente torcido"))
                yield break;
            if (stage == "abrazadera")
            {
                yield return UsePositionForClamp();
                yield return Photo("01-fleje-torcido");
            }
            yield return Action(Act.RepairLamp);
            yield return WaitFor(() => Story.ClampAngle < 1, 2);
            if (!Check(Has(VillageCrisis.RepairedLamp) && Story.ClampAngle < 1 && Bag() == bagBefore,
                       "El gato endereza la abrazadera sin gastar objetos y la mecha queda firme"))
                yield break;
            if (stage == "abrazadera")
                yield return Photo("02-fleje-enderezado");
            yield return Reload("Farol reparado antes de cambiar su destino");
            if (blocked || !Check(Story.ClampAngle < 1 && Has(VillageCrisis.RepairedLamp),
                                  "La abrazadera permanece firme tras guardar y cargar"))
                yield break;
            yield return Action(Act.LampPlan, 0, false);
            yield return Answer(1);
            yield return Action(Act.Upgrade, 0, false);
            yield return Answer(1);
            if (blocked || !Check(VillageCrisis.Plan == 1 && VillageCrisis.Upgrade == 1 && Has(VillageCrisis.RepairedLamp) &&
                                      !Has(VillageCrisis.Ready),
                                  "El reparto y la mejora se modifican antes de dar la señal"))
                yield break;
            if (stage == "abrazadera")
                yield break;
            yield return Action(Act.Defend, 0, false);
            yield return Lines();
            yield return Press(GamepadButton.East);
            yield return Wait(.18f);
            if (!Check(!Has(VillageCrisis.Ready), "Cerrar la confirmación conserva el ensayo de defensa"))
                yield break;
            yield return Action(Act.Defend, 0, false);
            yield return Answer(0);
            yield return Reload("Defensa confirmada con el puente nordeste preparado");
            if (blocked || !Check(Has(VillageCrisis.Ready) && VillageCrisis.Plan == 1, "El punto de reintento conserva el reparto"))
                yield break;
            Vector3[] eastRoad = { P(5.3f, -4.7f),  P(6.9f, -1.8f),  P(7.0f, 1.0f),   P(6.3f, 6.6f),  P(10, 11),
                                   P(13.4f, 16.8f), P(16.8f, 22),    P(21.5f, 24.6f), P(24.2f, 30),   P(24.8f, 36),
                                   P(24.6f, 41),    P(23.6f, 44.2f), P(22.4f, 45.6f), P(18.2f, 45.6f) };
            foreach (int i in new[] { 1, 0 })
            {
                if (continuous)
                {
                    if (i == 1)
                        yield return Route("Al farol del puente de piedra", eastRoad);
                    else
                    {
                        yield return Route("Vuelta del puente de piedra a la plaza", eastRoad.Reverse().ToArray());
                        yield return Route("Del puesto de lámparas al puente sur", P(3, -6), P(0, -8.4f), P(-2.8f, -10.5f),
                                           P(-3.2f, -14.3f), P(-3.3f, -18.4f), P(-4, -22));
                    }
                    if (blocked)
                        yield break;
                }
                var lamp = S(Act.BridgeLamp, i);
                yield return Action(Act.BridgeLamp, i);
                if (blocked || !Check(Has(VillageCrisis.Lamp(i)) && !Has(VillageCrisis.Moved(i)),
                                      "La lámpara protege el acceso; los vecinos esperan al otro lado"))
                    yield break;
                var enemy = FindObjectsByType<Corteza>()
                                .OrderBy(e => Vector3.Distance(e.transform.position, lamp.transform.position))
                                .First();
                var start = Time.realtimeSinceStartup;
                while (!Has(VillageCrisis.Safe(i)) && Time.realtimeSinceStartup - start < 60)
                {
                    Vector3 line = Flat(enemy.transform.position - Motor.transform.position);
                    if (line.magnitude > 1.1f)
                        yield return Hold(StickFor(line), .27f);
                    else
                    {
                        yield return Hold(StickFor(line), .06f);
                        yield return Press(GamepadButton.West);
                        yield return Wait(.24f);
                    }
                    if (enemy.Current == Corteza.State.Windup)
                        yield return Press(GamepadButton.North);
                }
                if (!Check(Has(VillageCrisis.Safe(i)), "El gato desarma la Corteza real de la cabecera " + i))
                    yield break;
                yield return Action(Act.Escort, i);
                yield return WaitFor(() => Has(VillageCrisis.Moved(i)), 6);
                if (!Check(Has(VillageCrisis.Moved(i)), "Los evacuados alcanzan el refugio " + i))
                    yield break;
            }
            yield return Photo("02-dos-puentes-seguros");
            Check(VillageCrisis.BothRoads && !Has(VillageCrisis.BrumoSeen),
                  "Las dos evacuaciones abren la investigación de la casa");
        }
        IEnumerator House()
        {
            if (continuous)
                yield return Route("Del puente sur a la plaza de Brumo", P(-4, -22), P(-3.3f, -18.4f), P(-3.2f, -14.3f),
                                   P(-2.8f, -10.5f), P(0, -8.4f), P(-3.2f, -5.2f), P(-5.3f, -2.1f), P(-5.0f, 2.5f));
            yield return Action(Act.WitnessBrumo);
            if (blocked)
                yield break;
            yield return Action(Act.EnterHall);
            yield return Wait(1.2f);
            if (!Check(director.Target == CameraDirector.Mode.Ter, "Entrada al vestíbulo TER seguro"))
                yield break;
            yield return Action(Act.InspectEcho);
            var mark = Spot("valdara.crisis.surco_de_la_casa") as InspectionPoint;
            yield return Near(mark);
            yield return Use(mark);
            yield return WaitFor(() => Inspecting, 4);
            if (!Check(Inspecting, "Los dos surcos se pueden leer en INS"))
                yield break;
            yield return Wait(1.05f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !Inspecting && Has(VillageCrisis.EchoExamined), 6);
            yield return Action(Act.DismissRefugees);
            yield return WaitFor(() => Has(VillageCrisis.HouseEmpty), 6);
            if (!Check(Has(VillageCrisis.HouseEmpty), "Se vacía la sala antes de abrir el sótano"))
                yield break;
            yield return Action(Act.EnterCellar);
            yield return Wait(1.3f);
            if (!Check(Story.InCellar && director.Target == CameraDirector.Mode.Iso,
                       "La defensa automática espera en ISO en la sala inferior"))
                yield break;
            var pipes = FindObjectsByType<VillageCrisisConduit>().OrderBy(p => p.transform.position.x).ToArray();
            for (int i = 0; i < 2; i++)
            {
                var pipe = pipes[i];
                Vector3 foot = pipe.transform.position + Vector3.back * .78f;
                yield return Travel(foot, .17f);
                yield return Hold(StickFor(Flat(pipe.transform.position - Motor.transform.position)), .10f);
                for (int j = 0; j < 4 && pipe.IsAlive; j++)
                {
                    yield return Press(GamepadButton.West);
                    yield return Wait(.48f);
                }
                if (!Check(!pipe.IsAlive && !Has(VillageCrisis.Pipe(i)), "La zarpa abre la raíz sin falsificar la prueba " + i))
                    yield break;
                yield return WaitFor(() => Motor.GetComponent<ResonancePulse>().CooldownRemaining <= 0, 5);
                yield return Press(GamepadButton.North);
                yield return Wait(.45f);
                if (!Check(Has(VillageCrisis.Pipe(i)), "El pulso separa el conducto " + i))
                    yield break;
            }
            yield return Action(Act.LeaveCellar);
            yield return Wait(1.05f);
            yield return Action(Act.LeaveHall);
            yield return Wait(1.05f);
            for (int i = 0; i < 3; i++)
            {
                yield return Action(Act.Support, i, false);
                yield return Answer(0);
                if (blocked || !Check(Has(VillageCrisis.Support(i)), "El testimonio estabiliza el sector " + i))
                    yield break;
            }
            if (!Check(Has(VillageCrisis.Network) && !Has(VillageCrisis.Well),
                       "El circuito está listo y la transferencia espera una confirmación"))
                yield break;
            yield return Action(Act.Transfer, 0, false);
            yield return Lines();
            yield return Press(GamepadButton.East);
            yield return Wait(.15f);
            if (!Check(!Has(VillageCrisis.Well), "Aplazar la transferencia mantiene el acceso pendiente"))
                yield break;
            yield return Action(Act.Transfer, 0, false);
            yield return Answer(0);
            yield return Reload("Red y pozo estabilizados");
            if (blocked)
                yield break;
            Check(Has(VillageCrisis.Well) &&
                      Spot(VillageCrisis.ToUnderground).GetAvailability(Interactor, out _) == Availability.Ready,
                  "Pozo accesible y red persistente tras la carga");
            yield return Photo("03-la-red-del-pozo");
        }
    }
}
#endif
