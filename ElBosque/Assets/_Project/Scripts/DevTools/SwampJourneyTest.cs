#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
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
        static bool changeFirst;
        static bool continuing;
        protected override string Title => "Pantano · del taller a la voz de Eira";
        protected override string OutputFolder => output;
        public static void Run(string folder, bool withChange = false, bool campaignLoaded=false)
        {
            output = folder;
            changeFirst = withChange; continuing=campaignLoaded;
            Directory.CreateDirectory(folder);
            Launch<SwampJourneyTest>();
        }
        bool Ready(string id) => Spot(id) && Spot(id).GetAvailability(Interactor, out _) == Availability.Ready;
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
                yield break;
            }
            point.Interact(Interactor);
            yield return Frames(2);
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
            yield return Take("pantano.voz.timo");
            yield return Take("pantano.antesala.bobina");
            yield return Take("pantano.antesala.lector");
            foreach (int n in new[] { 3, 1, 3 })
                yield return Take("pantano.antesala.contacto_" + n);
            Check(!Q.Has(Q.Recording) && Q.Has(Q.Contact + "2") && !Q.Has(Q.Contact + "2.puesto"),
                  "Desconectar preserva el contacto registrado antes de completar los tres");
            yield return Take("pantano.antesala.auricular");
            yield return Take("pantano.antesala.contacto_2");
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
            yield return Take("pantano.laboratorio.maestra");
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
                    var previous=SceneManager.GetActiveScene().name;
                    var gate=Spot(id) as GardenPassage;
                    yield return WaitFor(()=>gate && gate.GetAvailability(Interactor,out _)==Availability.Ready,5);
                    if(!Check(gate && Ready(id),"El enlace con el Jardín sigue disponible tras cotejar Memoria: "+id))yield break;
                    gate.Interact(Interactor);
                    yield return WaitFor(()=>SceneManager.GetActiveScene().name!=previous,16);
                    Bind();yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe,5);
                }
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
