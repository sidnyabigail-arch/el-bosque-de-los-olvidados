#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using J = ElBosque.Mission.HeartJourney;

namespace ElBosque.DevTools
{
    /// <summary>
    /// R7 · el final de la campaña con mando virtual, una prueba por bloque: «asamblea» (C12.01–C12.02), «enlace»
    /// (Valdara ↔ Corazón), «fase1» (claros y soportes), «fase2» (la casa copiada), «fase3» (sello y permisos) y «epilogo»
    /// (amanecer, carta, visita de Alma). Cada bloque parte de una copia de partida y deja la suya en <c>partidas</c> para el
    /// siguiente. Usa sus propias ranuras (r7_prueba*.json): nunca escribe la partida del jugador. Los saltos entre sitios
    /// lejanos y lo que dependería de esquivar en combate son atajos anotados en recorrido.txt.
    /// </summary>
    public sealed class FinalCampanaTest : RecorridoConMandoTest
    {
        const string Slot = "r7_prueba.json", LooseSlot = "r7_prueba_suelta.json";
        static string folder, block, startSave, chain;
        static int loads;
        int shortcuts;

        protected override string Title => "Final de la campaña · " + block;
        protected override string OutputFolder => folder;

        public static void Run(string output, string part, string start, string partidas)
        {
            folder = output; block = part; startSave = start; chain = partidas;
            Directory.CreateDirectory(output);
            Directory.CreateDirectory(partidas);
            File.WriteAllText(Path.Combine(output, "recorrido.txt"), "");
            Launch<FinalCampanaTest>();
        }

        static bool H(string key) => GameState.Reached(key);
        J Journey => FindAnyObjectByType<J>();
        bool Ready(string id) => Spot(id) && Spot(id).GetAvailability(Interactor, out _) == Availability.Ready;

        // ---------- ranuras propias ----------

        static void Redirect(Scene scene, LoadSceneMode mode) { loads++; Redirect(); }
        static void Redirect()
        {
            const BindingFlags F = BindingFlags.NonPublic | BindingFlags.Instance;
            foreach (var save in FindObjectsByType<SaveSystem>(FindObjectsInactive.Include))
            {
                typeof(SaveSystem).GetField("fileName", F).SetValue(save, Slot);
                var loose = typeof(SaveSystem).GetField("standaloneFile", F);
                if (!string.IsNullOrEmpty((string)loose.GetValue(save))) loose.SetValue(save, LooseSlot);
            }
        }
        void OnDisable() => SceneManager.sceneLoaded -= Redirect;

        IEnumerator LoadCopy(string file, string label)
        {
            if (blocked) yield break;
            if (!Check(File.Exists(file), "Existe la copia de partida · " + Path.GetFileName(file))) { blocked = true; yield break; }
            string slot = Path.Combine(Application.persistentDataPath, Slot);
            File.Copy(file, slot, true);
            var save = FindAnyObjectByType<SaveSystem>();
            var database = (GameDatabase)typeof(SaveSystem).GetField("database", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(save);
            int before = loads;
            if (!Check(SaveSystem.LoadFile(slot, "Valdara", database), "Cargar la copia · " + label)) { blocked = true; yield break; }
            yield return WaitFor(() => loads > before, 30);
            yield return Frames(20);
            Bind();
            yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked, 10);
            Log("Cargada " + Path.GetFileName(file) + " en " + SceneManager.GetActiveScene().name);
        }

        IEnumerator SaveAs(string label, string name)
        {
            if (blocked) yield break;
            var save = FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(() => !talk.IsRunning && !Journey.Crossing && !Motor.IsLocked, 8);
            save.RequestSave(label);
            yield return WaitFor(() => !save.SavePending, 8);
            bool ok = !save.SavePending && Path.GetFileName(save.FilePath) == Slot && File.Exists(save.FilePath);
            if (!Check(ok, "Guardar en la ranura de prueba · " + label + " → " + name)) { blocked = true; yield break; }
            File.Copy(save.FilePath, Path.Combine(chain, name), true);
            File.Copy(save.FilePath, Path.Combine(folder, name), true);
        }

        // ---------- moverse y actuar ----------

        /// <summary>Salto a un hueco libre junto a un punto (los paseos largos entre barrios no son lo que se prueba aquí).</summary>
        bool Near(Vector3 point, float distance)
        {
            Vector3 away = Flat(Motor.transform.position - point);
            if (away.sqrMagnitude < .01f) away = Vector3.back;
            away.Normalize();
            foreach (float angle in new[] { 0f, 45f, -45f, 90f, -90f, 135f, -135f, 180f })
            {
                Vector3 probe = point + Quaternion.Euler(0, angle, 0) * away * distance;
                var hits = Physics.RaycastAll(probe + Vector3.up * 1.6f, Vector3.down, 3.4f, ~0, QueryTriggerInteraction.Ignore)
                    .Where(h => !h.collider.transform.IsChildOf(Motor.transform) && h.normal.y > .6f)
                    .OrderBy(h => h.distance).ToArray();
                if (hits.Length == 0) continue;
                Vector3 feet = hits[0].point + Vector3.up * .03f;
                if (!Motor.IsSpaceFree(feet)) continue;
                Vector3 look = Flat(point - feet);
                Motor.Teleport(feet, Quaternion.LookRotation(look.sqrMagnitude > .001f ? look : Vector3.forward));
                Physics.SyncTransforms();
                return true;
            }
            return false;
        }

        IEnumerator Act(string id, string choice = null, bool walkOnly = false)
        {
            if (blocked) yield break;
            yield return WaitFor(() => Ready(id), 4);
            var spot = Spot(id);
            if (!Check(spot && Ready(id), "Acción disponible · " + id + (spot ? " «" + spot.Prompt + "»" : ""))) { blocked = true; yield break; }
            if (block != "asamblea-a-pie" && !walkOnly && Flat(spot.InteractionPoint - Motor.transform.position).magnitude > 2.2f && !Near(spot.InteractionPoint, 1.15f))
                Log("Sin hueco libre junto a " + id + ": voy a pie desde aquí");
            yield return Frames(2);
            yield return Use(spot);
            if (blocked) yield break;
            yield return Frames(3);
            if (talk.IsRunning)
            {
                if (choice != null) yield return Choose(choice);
                yield return Lines();
            }
            yield return WaitFor(() => !talk.IsRunning, 3);
        }

        IEnumerator DelTallerALaPlaza() => Route("Desde el taller al soporte de la plaza", P(14.8f, 23.9f),
            P(12.4f, 18.4f), P(10.7f, 12.4f), P(7.6f, 7.4f), P(5.6f, 3.6f));

        IEnumerator Converse()
        {
            yield return WaitFor(() => talk.IsRunning, 4);
            if (talk.IsRunning) yield return Lines();
            yield return WaitFor(() => !talk.IsRunning, 3);
        }

        IEnumerator Travelled(string scene, bool waitForControl = true)
        {
            yield return WaitFor(() => SceneManager.GetActiveScene().name == scene, 40);
            if (!Check(SceneManager.GetActiveScene().name == scene, "El poste lleva a " + scene)) { blocked = true; yield break; }
            if (waitForControl) yield return Frames(20);
            Bind();
            if (waitForControl) yield return WaitFor(() => director.IsCameraSafe && !Motor.IsLocked, 10);
        }

        /// <summary>Un zarpazo abre el conducto y la campanilla lo devuelve. El gato queda protegido: aquí se prueba el
        /// orden de la defensa y lo que guarda la campaña, no las esquivas (esas las prueba el ensayo de Sandbox).</summary>
        IEnumerator Restore(System.Func<SoporteConservador> target, string label, float seconds = 60f)
        {
            var health = Motor.GetComponent<Health>();
            var pulse = Motor.GetComponent<ResonancePulse>();
            float limit = Time.time + seconds;
            SoporteConservador support = null;
            while (Time.time < limit && !blocked)
            {
                // El anillo ya puede señalar otro soporte al terminar la animación del pulso.
                // Registra el que acabamos de restaurar antes de volver a consultar la marca.
                if (support && support.Restaurado) break;
                support = target();
                if (!support || support.Restaurado) break;
                health.Restore(health.Max, 3f);
                if (!support.ConductoRoto)
                {
                    if (!support.IsAlive) { yield return Wait(.1f); continue; }
                    if (Flat(support.PuntoDeGolpe - Motor.transform.position).magnitude > 1.1f) Near(support.PuntoDeGolpe, .85f);
                    yield return Press(GamepadButton.West);
                    yield return Wait(.4f);
                    if (!support.ConductoRoto && support.IsAlive)
                    {
                        shortcuts++;
                        Log("Atajo · golpe directo al conducto de " + support.name + " (el zarpazo no lo alcanzó)");
                        support.TakeHit(new Hit { Source = Motor.gameObject, Amount = 1, Direction = Motor.transform.forward,
                                                  Point = support.PuntoDeGolpe, HasPoint = true });
                    }
                    continue;
                }
                if (float.IsPositiveInfinity(support.ResonanceDistance(support.PuntoDePulso))) { yield return Wait(.1f); continue; }
                if (Flat(support.PuntoDePulso - Motor.transform.position).magnitude > 1.6f) Near(support.PuntoDePulso, 1.0f);
                if (pulse) yield return WaitFor(() => pulse.CooldownRemaining <= 0f, 2f);
                yield return Press(GamepadButton.North);
                yield return Wait(.35f);
            }
            Check(support && support.Restaurado, "Zarpazo y campanilla restauran · " + label);
        }

        // ---------- bloques ----------

        protected override IEnumerator Checks()
        {
            SceneManager.sceneLoaded -= Redirect;
            SceneManager.sceneLoaded += Redirect;
            Redirect();
            Bind();
            yield return LoadCopy(startSave, block);
            switch (block)
            {
                case "asamblea": yield return Assembly(); break;
                case "asamblea-a-pie":
                    yield return Assembly();
                    if (!blocked && H(J.Departure))
                    {
                        yield return Route("Del puesto de Mora al arco norte por el puente de piedra",
                            P(7, 1), P(6.3f, 6.6f), P(10, 11), P(13.4f, 16.8f), P(16.8f, 22),
                            P(21.5f, 24.6f), P(24.2f, 30), P(24.8f, 36), P(24.6f, 41), P(23.6f, 44.2f),
                            P(22.4f, 45.6f), P(18.2f, 45.6f), P(14, 45.6f), P(11, 48.3f), P(6, 52.4f), P(4.5f, 54.7f));
                        if (blocked) break;
                        yield return Use(Spot(J.ValdaraGate));
                        if (blocked) break;
                        yield return Travelled("CorazonBlanco");
                        var back = Spot(J.HeartGate);
                        if (!Check(!blocked && back && Flat(back.InteractionPoint - Motor.transform.position).magnitude < 4f
                            && J.AllDecided && H(J.Distributed) && !H(J.Clearing(0)) && !H(J.Clearing(1)),
                            "Llegada al pie del Corazón con las cuatro decisiones y los dos claros pendientes")) break;
                        yield return SaveAs("Desde el lector y la asamblea hasta el pie del Corazón", "entrada-del-corazon.json");
                    }
                    break;
                case "enlace": yield return Link(); break;
                case "fase1": yield return Supports(); break;
                case "fase2": yield return CopiedHouse(); break;
                case "fase3": yield return Seal(); break;
                case "pacto":
                case "pacto-omitir": yield return RestorePact(); break;
                case "ligaduras": yield return DuelOnFoot(); break;
                case "epilogo": yield return Epilogue(); break;
                default: Stop("Bloque desconocido: " + block); break;
            }
            Log($"Atajos usados: {shortcuts}");
            SceneManager.sceneLoaded -= Redirect;
        }

        IEnumerator Assembly()
        {
            if (!Check(SceneManager.GetActiveScene().name == "Valdara" && J.ReaderDone && !H(J.Distributed) && !H(J.Departure),
                       "C11 terminado: el lector está preparado y la autoridad todavía no está repartida")) yield break;
            Check(Objective().Contains("asamblea"), "El objetivo lleva a la asamblea · «" + Objective() + "»");
            Check(!Spot(J.ValdaraGate), "El arco del norte sigue cerrado antes del consentimiento");
            var mora = Spot("valdara.final.assembly.0");
            if (!Check(mora, "Mora espera la asamblea en su puesto de mapas")) yield break;
            if (block != "asamblea-a-pie") Near(mora.InteractionPoint, 2.4f);
            yield return Wait(.8f);
            yield return Photo("asamblea-01-antes");
            yield return Act("valdara.final.assembly.0");
            Check(H(J.Presented) && spoken.Any(s => s.Contains("por ahí se vuelve")), "La asamblea se presenta en la plaza (C12.01)");
            var witness = Spot("valdara.final.witness.0");
            string why = null;
            Check(witness && witness.GetAvailability(Interactor, out why) == Availability.Blocked && why != null && why.Contains("Falta escuchar"),
                  "El soporte espera a que cada portavoz decida");
            for (int i = 0; i < J.Speakers.Length && !blocked; i++)
            {
                if (block == "asamblea-a-pie" && i == 2) yield return CaminoDeBrumoALira();
                if (block == "asamblea-a-pie" && i == 3) yield return CaminoDeLiraATimo();
                if (blocked) yield break;
                yield return Act("valdara.final.speaker." + i, "decide");
                yield return Frames(4);
                Check(H(J.Decision(i)), J.Speakers[i] + " decide por su cuenta");
                var lantern = GameObject.Find("Farol de " + J.Speakers[i]);
                Check(lantern && lantern.activeInHierarchy, "Farol encendido para " + J.Speakers[i] + " (forma y luz, no solo color)");
                if (i == 0) { yield return Wait(.5f); yield return Photo("asamblea-02-farol-de-mora"); }
            }
            if (block == "asamblea-a-pie") yield return DelTallerALaPlaza();
            yield return Act("valdara.final.witness.0");
            yield return Frames(4);
            Check(H(J.Carrying) && !H(J.Distributed), "El michi recoge las tres mechas antes de llevarlas");
            foreach (int slot in new[] { 1, 0, 2 })
            {
                if (block == "asamblea-a-pie" && slot == 0)
                {
                    yield return Route("Del puesto de mapas al cruce de la biblioteca", P(3f, 2f), P(-4f, 2f), P(-9f, 1.1f), P(-13.2f, 2.4f));
                    yield return CaminoDeBrumoALira();
                }
                if (block == "asamblea-a-pie" && slot == 2) yield return CaminoDeLiraATimo();
                yield return Act("valdara.final.deliver." + slot);
                if (blocked) yield break;
                yield return Frames(4);
                Check(H(J.Delivered(slot)) && !Ready("valdara.final.deliver." + slot), "La entrega de " + J.Names[slot] + " es única");
                if (slot == 1)
                {
                    var autosave = FindAnyObjectByType<SaveSystem>();
                    yield return WaitFor(() => autosave.HasSave && !autosave.SavePending &&
                        File.ReadAllText(autosave.FilePath).Contains(J.Delivered(slot)), 8);
                    if (!Check(autosave.HasSave && File.ReadAllText(autosave.FilePath).Contains(J.Delivered(slot)),
                               "El juego autoguarda el primer puesto sin pedir guardar")) { blocked = true; yield break; }
                    string intermediate = Path.Combine(folder, "primer-puesto.json");
                    File.Copy(autosave.FilePath, intermediate, true);
                    yield return LoadCopy(intermediate, "Cambio en el farol de Mora");
                    Check(H(J.Delivered(1)) && Ready("valdara.final.deliver.0") && !H(J.Distributed), "Cargar conserva la primera entrega y los otros puestos");
                }
            }
            if (block == "asamblea-a-pie") yield return DelTallerALaPlaza();
            yield return Act("valdara.final.witness.0");
            yield return Frames(4);
            Check(H(J.Distributed) && !H(J.Departure), "Los testimonios reparten la autoridad; nadie ha partido aún");
            var glow = GameObject.Find("Los testimonios en el soporte");
            Check(glow && glow.activeInHierarchy, "El soporte de la plaza late con tres mechas");
            yield return Wait(.6f);
            yield return Photo("asamblea-03-soporte");
            yield return Reload("La aldea reparte el sostén");
            Check(H(J.Distributed) && Ready("valdara.final.leave.0"), "Cargar conserva el reparto y a Nara en la plaza");
            yield return Act("valdara.final.leave.0");
            Check(H(J.Prepared) && spoken.Any(s => s.Contains("¿Y si tengo que volver?")), "Nara habla antes de partir");
            yield return Act("valdara.final.depart.0");
            yield return Frames(4);
            Check(H(J.Departure), "corazon_partida_acordada tras el consentimiento");
            var gate = Spot(J.ValdaraGate);
            if (!Check(gate && Ready(J.ValdaraGate), "El poste del arco norte ofrece «" + (gate ? gate.Prompt : "") + "»")) yield break;
            if (block != "asamblea-a-pie") Near(gate.InteractionPoint, 2.0f);
            yield return Wait(.8f);
            yield return Photo("asamblea-04-poste");
            yield return SaveAs("Preparados para el Corazón Blanco", "r7-partida-acordada.json");
        }

        IEnumerator Link()
        {
            if (!Check(H(J.Departure) && Spot(J.ValdaraGate), "Partida acordada y poste del arco norte")) yield break;
            yield return Act(J.ValdaraGate);
            yield return Travelled("CorazonBlanco");
            if (blocked) yield break;
            var back = Spot(J.HeartGate);
            Check(back && Flat(back.InteractionPoint - Motor.transform.position).magnitude < 4f, "Llegada junto al poste del pie de la subida");
            Check(Path.GetFileName(FindAnyObjectByType<SaveSystem>().FilePath) == Slot, "En campaña, el Corazón guarda en la partida de la campaña");
            Check(Objective().Contains("claros"), "El objetivo apunta a los claros · «" + Objective() + "»");
            yield return Wait(.6f);
            yield return Photo("enlace-01-llegada");
            yield return Act(J.HeartGate);
            yield return Travelled("Valdara");
            if (blocked) yield break;
            var gate = Spot(J.ValdaraGate);
            Check(gate && Flat(gate.InteractionPoint - Motor.transform.position).magnitude < 4f, "La vuelta voluntaria termina en el arco norte");
            Check(Objective().Contains("arco del norte"), "En Valdara se puede terminar lo pendiente · «" + Objective() + "»");
            yield return Wait(.6f);
            yield return Photo("enlace-02-vuelta");
            yield return Act(J.ValdaraGate);
            yield return Travelled("CorazonBlanco");
            yield return SaveAs("En el Corazón Blanco", "r7-en-el-corazon.json");
        }

        IEnumerator LeaveRing()
        {
            var exit = Spot("corazon.final.retreat.0");
            if (!Check(exit && Ready("corazon.final.retreat.0"), "Hay una salida durante la defensa")) { blocked = true; yield break; }
            Motor.GetComponent<Health>().Restore(Motor.GetComponent<Health>().Max, 3f);
            Near(exit.InteractionPoint, .85f);
            yield return WaitFor(() => Interactor.Current == (IInteractable)exit && Interactor.CurrentAvailability == Availability.Ready, 2f);
            if (!Check(Interactor.Current == (IInteractable)exit && Interactor.CurrentAvailability == Availability.Ready,
                       "El gato alcanza la salida del anillo")) { blocked = true; yield break; }
            yield return HoldState(new GamepadState().WithButton(GamepadButton.South), exit.HoldSeconds + .18f);
        }

        IEnumerator Supports()
        {
            var journey = Journey;
            if (!Check(SceneManager.GetActiveScene().name == "CorazonBlanco" && journey && journey.Defence, "Partida en el Corazón Blanco")) yield break;
            for (int i = 0; i < 2 && !blocked; i++)
            {
                yield return Act("corazon.final.refuge." + i);
                yield return Act("corazon.final.defences." + i);
                yield return Act("corazon.final.encounter." + i);
                if (blocked) yield break;
                var clearing = Journey.Clearings[i];
                if (!Check(clearing.Active, "El claro " + (i + 1) + " se defiende")) yield break;
                if (i == 0) { yield return Wait(1.2f); yield return Photo("fases-01-claro"); }
                yield return Restore(() => clearing.Conductor, "conducto del claro " + (i + 1), 40f);
                yield return Frames(3);
                Check(H(J.Clearing(i)) && !clearing.Active, "El claro " + (i + 1) + " queda libre");
                if (i == 0)
                {
                    yield return Reload("El claro 1 queda libre");
                    Check(H(J.Clearing(0)) && Journey.Clearings[0].Conductor.Restaurado, "Cargar conserva el claro libre");
                }
            }
            yield return Act("corazon.final.meetkeeper.0");
            Check(H(J.Met), "El Conservador se presenta ante el círculo de raíces (C12.04)");
            yield return Act("corazon.final.meetkeeper.0");
            var defence = Journey.Defence;
            yield return WaitFor(() => defence.Estado == EnsayoConservador.Fase.Defensa, 6);
            if (!Check(defence.Estado == EnsayoConservador.Fase.Defensa && defence.Campana, "Fase 1 · entrar en el anillo")) yield break;
            SoporteConservador first = null;
            yield return Restore(() => first = defence.SoporteMarcado ?? first, "primer soporte");
            int kept = System.Array.IndexOf(defence.Soportes, first);
            Check(kept >= 0 && H(J.Kept(kept)), "El soporte de " + (kept >= 0 ? J.Names[kept] : "?") + " queda estable");
            if (kept < 0) { blocked = true; yield break; }
            yield return Wait(.4f);
            yield return Photo("fases-02-soporte");
            yield return LeaveRing();
            if (blocked) yield break;
            yield return WaitFor(() => !Journey.Crossing && defence.Estado == EnsayoConservador.Fase.Fuera, 6);
            Check(defence.Estado == EnsayoConservador.Fase.Fuera && defence.Soportes[kept].Restaurado &&
                  defence.Soportes.Where((s, k) => k != kept).All(s => !s.Restaurado), "Al salir, solo sigue en pie el soporte estable");
            yield return Reload("Fuera del anillo");
            defence = Journey.Defence;
            Check(H(J.Kept(kept)) && defence.Soportes[kept].Restaurado, "Cargar conserva el soporte estable");
            yield return Act("corazon.final.meetkeeper.0");
            yield return WaitFor(() => defence.Estado == EnsayoConservador.Fase.Defensa, 6);
            Check(defence.Soportes[kept].Restaurado && defence.Presion == 1, "Al volver a entrar, el soporte estable no se repite");
            for (int n = 0; n < 2 && !blocked; n++)
            {
                SoporteConservador next = null;
                yield return Restore(() => next = defence.SoporteMarcado ?? next, "soporte " + (n + 2));
            }
            yield return WaitFor(() => H(J.First) && !Journey.Crossing, 10);
            Check(H(J.First) && defence.Estado == EnsayoConservador.Fase.Fuera, "Los tres testimonios alcanzan el núcleo: se rompe el control local");
            yield return Converse();
            Check(H(J.Welcomed) && spoken.Any(s => s.Contains("Podemos quedarnos aquí")), "La casa copiada recibe con la voz de Alma (C13.02)");
            yield return Wait(.6f);
            yield return Photo("fases-03-casa");
            yield return SaveAs("Dentro de la casa del archivo", "r7-fase1-casa.json");
        }

        IEnumerator CopiedHouse()
        {
            if (!Check(J.InStudy && !H(J.Postponed), "Partida dentro de la casa copiada")) yield break;
            yield return Act("corazon.final.kitchenwindow.0");
            Check(H(J.Window), "Primera inspección · la ventana");
            yield return Act("corazon.final.leavehouse.0");
            yield return WaitFor(() => !Journey.Crossing, 6);
            Check(H(J.Postponed) && !Ready("corazon.final.kitchencups.0"), "Salir de la casa a mitad de la fase");
            yield return Reload("Fuera de la casa del archivo");
            Check(H(J.Window) && H(J.Postponed), "Cargar conserva lo cotejado");
            yield return Act("corazon.final.meetkeeper.0");
            yield return WaitFor(() => !Journey.Crossing, 6);
            Check(!H(J.Postponed) && Ready("corazon.final.kitchencups.0"), "Se vuelve a la casa desde el círculo");
            yield return Act("corazon.final.kitchencups.0");
            Check(H(J.Cups), "Segunda inspección · las dos tazas");
            yield return Act("corazon.final.falsebell.0");
            Check(H(J.Bell), "Tercera inspección · la campanilla sin firma");
            yield return Wait(.4f);
            yield return Photo("fases-04-cocina");
            var bell = Spot("corazon.final.falsebell.0");
            if (!bell) { Stop("Falta la campanilla de la mesa"); yield break; }
            Near(bell.InteractionPoint, .9f);
            yield return Wait(.3f);
            yield return Press(GamepadButton.North);
            yield return WaitFor(() => H(J.House), 3);
            Check(H(J.House), "La campanilla real deshace la casa copiada");
            yield return WaitFor(() => !Journey.Crossing, 6);
            yield return SaveAs("El croquis deshace la casa copiada", "r7-fase2-sello.json");
        }

        IEnumerator DuelOnFoot()
        {
            if (!Check(H(J.House) && !H(J.Last), "La casa está resuelta y faltan las ligaduras")) yield break;
            yield return Act("corazon.final.meetkeeper.0", walkOnly: true);
            if (blocked) yield break;
            var defence = Journey.Defence;
            yield return WaitFor(() => defence.DueloDelSello, 8);
            if (!Check(defence.FaseFinal && defence.DueloDelSello && defence.LigadurasRotas == 0,
                "El Conservador comienza con tres ligaduras pendientes")) yield break;
            yield return PasosDelSelloTest.Recorrer(defence,Pad,(ok,msg)=>Check(ok,msg));
            var seal = FindAnyObjectByType<SelloDelConservador>();
            var pulse = Motor.GetComponent<ResonancePulse>();
            var combat = Motor.GetComponent<CatCombat>();
            var life = Motor.GetComponent<Health>();
            var charge = FindAnyObjectByType<EmbateConservador>();
            const float orbit = 5.3f;
            var warnings = FindObjectsByType<AtaquesConservador>();
            var warningField = typeof(AtaquesConservador).GetField("grupo", BindingFlags.Instance | BindingFlags.NonPublic);
            void RecordHit(Hit hit) => Log($"Impacto de {hit.Source.name} · {life.Current} corazones");
            life.Damaged += RecordHit;
            var cracks = charge.GetComponentsInChildren<MeshRenderer>(true).Where(mesh => mesh.name == "Grieta candente del Embate").ToArray();
            var drawing = new MaterialPropertyBlock();
            Vector3 AroundCracks(Vector3 origin, Vector3 intended)
            {
                Vector3 best = intended.normalized;
                float top = float.NegativeInfinity;
                for(int turn = -6; turn <= 6; turn++)
                {
                    Vector3 direction = Quaternion.AngleAxis(30f * turn, Vector3.up) * intended.normalized;
                    float score = Vector3.Dot(direction, intended.normalized);
                    foreach (var crack in cracks)
                    {
                        if (!crack.enabled) continue;
                        crack.GetPropertyBlock(drawing);
                        float start = Mathf.Max(0, drawing.GetFloat("_Cierre"));
                        float finish = Mathf.Min(drawing.GetFloat("_Longitud"),drawing.GetFloat("_Frente") + .9f);
                        if(start>finish) continue;
                        for(int step=1; step<=4; step++)
                        {
                            Vector3 point = crack.transform.InverseTransformPoint(origin + direction * (.38f * step));
                            float distance = new Vector2(point.x, point.z - Mathf.Clamp(point.z, start, finish)).magnitude;
                            score -= Mathf.Max(0f, 1.25f-distance) * (5-step);
                        }
                    }
                    float radius = Flat(origin + direction * 1.4f - defence.transform.position).magnitude;
                    score -= Mathf.Max(0, radius-8.9f) * 3;
                    if(score>top) {top=score;best=direction;}
                }
                return best;
            }
            int priorKnots = 0;
            int priorHits = life.HitsTaken;
            float end = Time.time + 135f;
            bool dodged = false;
            Vector3 previous = Motor.transform.position;
            float travelled = 0;
            Log($"Inicio del duelo a pie · {life.Current}/{life.Max} corazones");
            while (Time.time < end && life.IsAlive && defence.Estado == EnsayoConservador.Fase.Defensa)
            {
                Vector3 position = Motor.transform.position;
                travelled += Flat(position - previous).magnitude;
                previous = position;
                if (defence.LigadurasRotas != priorKnots || life.HitsTaken != priorHits)
                {
                    Log($"Ligaduras {defence.LigadurasRotas}/3 · salud {life.Current} · orden {defence.UltimaOrden} · {travelled:F1} m a pie");
                    priorKnots = defence.LigadurasRotas;
                    priorHits = life.HitsTaken;
                }
                Vector3 toSeal = Flat(seal.transform.position - position);
                if (defence.BrechaAbierta)
                {
                    if (seal.Cortado && seal.ResonanceDistance(position + Vector3.up * .4f) < 2.45f && pulse.CooldownRemaining <= 0 && !combat.BlocksPulse)
                    {
                        yield return Press(GamepadButton.North);
                        continue;
                    }
                    if (seal.IsAlive && toSeal.magnitude < 1.55f && !combat.IsAttacking)
                    {
                        yield return HoldState(new GamepadState { leftStick = StickFor(toSeal) }.WithButton(GamepadButton.West), .08f);
                        continue;
                    }
                    yield return Hold(StickFor(AroundCracks(position,toSeal)), .08f, true, false);
                    continue;
                }
                Vector3 radial = Flat(position - defence.transform.position);
                Vector3 path = Vector3.Cross(radial.normalized, Vector3.up) + radial.normalized * Mathf.Clamp(orbit-radial.magnitude,-1.5f,1.5f);
                foreach(var warning in warnings)
                {
                    if (!warning.Ocupado || warning.Estado == AtaquesConservador.Fase.Retirada) continue;
                    var mark = (Transform)warningField.GetValue(warning);
                    if (!mark) continue;
                    Vector3 offset = Flat(position-mark.position);
                    if (warning.Actual == AtaquesConservador.Patron.Cerco && offset.magnitude < 3.2f)
                        path = offset.magnitude > .2f ? offset.normalized : -path;
                    if (warning.Actual == AtaquesConservador.Patron.Barrido && offset.magnitude < 3.5f)
                        path = Vector3.Dot(offset,mark.forward) > 0 ? mark.forward : -mark.forward;
                    if (warning.Actual == AtaquesConservador.Patron.Irrupcion)
                    {
                        Vector3 side = Vector3.Cross(Vector3.up,mark.forward);
                        path = Vector3.Dot(offset,side) > 0 ? side : -side;
                    }
                }
                if (charge.Ocupado && !charge.EnCarrera) {
                    Vector3 aside = Vector3.Cross(Vector3.up, charge.Direccion);
                    if (Vector3.Dot(aside,path)<0) aside=-aside;
                    path=aside;
                }
                path = AroundCracks(position,path);
                if (!charge.Ocupado) dodged = false;
                if (!dodged && charge.Ocupado && charge.Tiempo >= EmbateConservador.Aviso(2)-.02f)
                {
                    dodged = true;
                    yield return HoldState(new GamepadState { leftStick = StickFor(path) }.WithButton(GamepadButton.East), .12f);
                }
                else yield return Hold(StickFor(path), .08f, true, false);
            }
            yield return Hold(Vector2.zero, .1f);
            life.Damaged -= RecordHit;
            if (life.IsAlive) yield return WaitFor(() => H(J.Last), 3);
            Log($"Fin del duelo · {travelled:F1} m · {combat.DodgesStarted} esquivas · {combat.SwingsConnected} impactos · salud {life.Current}");
            // La campaña registra la renuncia y reinicia el contador de ligaduras al salir.
            if (!Check(H(J.Last) && priorKnots == 2 && combat.SwingsConnected >= 3 && life.IsAlive, "Las tres ligaduras ceden con movimiento, zarpazo y campanilla")) yield break;
            yield return Converse();
            yield return SaveAs("Renuncia del Conservador tras el duelo a pie", "r7-duelo-a-pie.json");
        }

        IEnumerator Seal()
        {
            if (!Check(H(J.House) && !H(J.Last), "Partida con la casa contrastada")) yield break;
            yield return Act("corazon.final.meetkeeper.0");
            var defence = Journey.Defence;
            yield return WaitFor(() => defence.Estado == EnsayoConservador.Fase.Defensa, 6);
            if (!Check(defence.FaseFinal && defence.Ligaduras == 3 && defence.Soportes.All(s => s.Restaurado),
                       "Fase 3 · el sello tiene tres ligaduras y los soportes siguen en pie")) yield break;
            yield return Wait(1f);
            yield return Photo("fases-05-sello");
            yield return LeaveRing();
            if (blocked) yield break;
            yield return WaitFor(() => !Journey.Crossing && defence.Estado == EnsayoConservador.Fase.Fuera, 6);
            Check(defence.Estado == EnsayoConservador.Fase.Fuera && defence.Soportes.All(s => s.Restaurado), "Salir del sello no deshace los soportes");
            yield return Reload("Fuera del anillo · el sello");
            yield return Act("corazon.final.meetkeeper.0");
            defence = Journey.Defence;
            yield return WaitFor(() => defence.Estado == EnsayoConservador.Fase.Defensa, 6);
            if (!Check(defence.FaseFinal, "Se vuelve directamente al sello")) yield break;
            yield return PasosDelSelloTest.Recorrer(defence,Pad,(ok,msg)=>Check(ok,msg));
            // Igual que en los claros, aislamos las esquivas. Cada ligadura debe responder al mando
            // durante su propia apertura y el encuentro debe reconocer la última por sí mismo.
            var sealBody = FindAnyObjectByType<SelloDelConservador>();
            if (!Check(sealBody, "El medallón está en la arena")) yield break;
            var health = Motor.GetComponent<Health>();
            var pulse = Motor.GetComponent<ResonancePulse>();
            Log("Ayuda de prueba · protección del gato y colocación junto al medallón durante cada apertura");
            for (int knot = 1; knot <= 3; knot++)
            {
                float limit = Time.time + 48f;
                while (defence.LigadurasRotas < knot && !H(J.Last) && Time.time < limit && !blocked)
                {
                    health.Restore(health.Max, 2f);
                    if (!defence.BrechaAbierta) { yield return Wait(.1f); continue; }
                    if (sealBody.IsAlive)
                    {
                        Near(sealBody.transform.position, 1.25f);
                        yield return Frames(2);
                        yield return Press(GamepadButton.West);
                        yield return Wait(.35f);
                    }
                    if (sealBody.Cortado && pulse.CooldownRemaining <= 0f)
                    {
                        yield return Press(GamepadButton.North);
                        yield return Wait(.2f);
                    }
                    else yield return Wait(.08f);
                }
                if (!Check(defence.LigadurasRotas >= knot || (knot == 3 && H(J.Last)),
                           "Zarpazo y campanilla liberan la ligadura " + knot)) yield break;
            }
            yield return WaitFor(() => H(J.Last), 3);
            yield return Converse();
            Check(H(J.Last) && spoken.Any(s => s.Contains("Y sus nombres")), "El Conservador renuncia (C13.04)");
            yield return RestorePact();
        }

        IEnumerator RestorePact()
        {
            if (!Check(H(J.Last) && !H(J.Restored), "La orden se detuvo y el pacto sigue pendiente")) yield break;
            for (int i = 0; i < 3 && !blocked; i++)
            {
                if(!H(J.Principle(i)))yield return Act("corazon.final.principle." + i);
                else Log("Engaste ya instalado en la partida de entrada · "+J.Names[i]);
                Check(H(J.Principle(i)), "El sello recibe " + J.Names[i]);
            }
            var seal = Spot("corazon.final.lastseal.0");
            if (!Check(seal, "El sello del árbol")) yield break;
            Near(seal.InteractionPoint, 1.0f);
            yield return Wait(.3f);
            // El último nudo acaba de consumir el pulso y el mando de prueba avanza el diálogo enseguida.
            var pulse = Motor.GetComponent<ResonancePulse>();
            yield return WaitFor(() => pulse.CooldownRemaining <= 0f, pulse.Cooldown + .5f);
            yield return Press(GamepadButton.North);
            yield return WaitFor(() => H(J.Restored), 3);
            Check(H(J.Restored), "La campanilla abre el filtro: pacto restaurado (C13.05)");
            yield return WaitFor(() => Cutscene.AnyPlaying, 5);
            var film = FindObjectsByType<Cutscene>().FirstOrDefault(c => c.PersistentId == "corazon/corto_retorno_al_arbol");
            if (!Check(film && film.IsPlaying, "La campanilla inicia el corto del pacto")) yield break;
            var autosave = FindAnyObjectByType<SaveSystem>();
            Check(autosave.LastLabel != "El pacto restaurado", "La partida previa sigue disponible mientras se proyecta la despedida");
            yield return WaitFor(() => film.CurrentTime >= 6 || !film.IsPlaying, 45);
            var form = GameObject.Find("Última forma del Conservador");
            var surface = form ? form.GetComponentInChildren<MeshRenderer>() : null;
            Check(surface && surface.sharedMaterial.shader.isSupported && surface.sharedMaterial.GetFloat("_CutHeight") > surface.bounds.min.y - .3f,
                "La silueta del Conservador se disuelve durante la despedida");
            if (block == "pacto-omitir")
            {
                Check(ElBosque.Vfx.Vfx.ReducedMotion, "Movimiento reducido activo al omitir la despedida");
                yield return Press(GamepadButton.East);
            }
            if(block!="pacto-omitir")
            {
                yield return WaitFor(()=>film.CurrentTime>=10.6f || !film.IsPlaying,30);
                var book=GameObject.Find("Registro de las órdenes del Conservador");
                var hand=Journey.transform.Find("Nara en la zona segura/Nara").GetComponentsInChildren<Transform>().FirstOrDefault(t=>t.name=="LeftHand");
                var stand=GameObject.Find("Atril del registro");
                Check(book && hand && stand && Vector3.Distance(book.transform.position,hand.position)<.22f &&
                    Vector3.Distance(book.transform.position,stand.transform.position)>.1f &&
                    stand.transform.Find("Tabla inclinada") && stand.transform.Find("Montante") &&
                    book.GetComponentInChildren<TextMesh>().text.Contains("CIERRE DE RUTAS"),"Nara levanta del atril el registro de órdenes con la mano izquierda");
                var ink=book?book.GetComponentInChildren<TextMesh>():null;
                if(ink)
                {
                    Vector3 print=Vector3.Scale(ink.GetComponent<MeshRenderer>().localBounds.size,ink.transform.localScale);
                    Check(print.x>.15f && print.x<=.50f && print.y>.03f && print.y<=.30f,
                        $"La tinta cabe entre los cantos del volumen ({print.x:F2} × {print.y:F2} m en la encuadernación)");
                }
                yield return Photo("fases-06-nara-registro");
            }
            yield return WaitFor(() => !film.IsPlaying, 45);
            Check(!film.IsPlaying && film.HasPlayed, "El corto devuelve el mando y queda visto");
            Check(!Journey.Defence.gameObject.activeInHierarchy && Spot(J.HeartGate), "El anillo se calma y el sendero vuelve a Valdara");
            yield return Wait(.8f);
            yield return WaitFor(() => autosave.LastLabel == "El pacto restaurado", 4);
            Check(autosave.LastLabel == "El pacto restaurado" && File.Exists(autosave.FilePath) &&
                File.ReadAllText(autosave.FilePath).Contains("\"corazon/corto_retorno_al_arbol\""),
                "El autoguardado del pacto incluye la despedida tras recuperar el control");
            yield return Photo("fases-06-pacto");
            yield return SaveAs("El pacto restaurado", "r7-pacto-restaurado.json");
            if (blocked) yield break;
            yield return LoadCopy(Path.Combine(folder, "r7-pacto-restaurado.json"), "Pacto después del corto");
            Check(!blocked && H(J.Restored) && GameState.IsConsumed("corazon/corto_retorno_al_arbol") &&
                  !Cutscene.AnyPlaying && !Journey.Defence.gameObject.activeInHierarchy,
                  "Recargar conserva el pacto y la despedida vista");
        }

        IEnumerator Epilogue()
        {
            if (!Check(H(J.Restored) && !GameState.IsConsumed(J.DawnSeen), "Partida con el pacto restaurado")) yield break;
            bool still = ElBosque.Vfx.Vfx.ReducedMotion;
            try { yield return PlayEpilogue(); }
            finally { ElBosque.Vfx.Vfx.ReducedMotion = still; }
        }

        bool InsideCabin() => director.Zone && director.Zone.ZoneId == "valdara.casa" &&
                              director.Target == ElBosque.Cameras.CameraDirector.Mode.Ter && director.IsCameraSafe;

        bool InNara() => director.Zone && director.Zone.ZoneId == J.NaraZone &&
                         director.Target == ElBosque.Cameras.CameraDirector.Mode.Ter && director.IsCameraSafe;

        IEnumerator VisitNara()
        {
            const string door = "valdara.final.visit.0", table = "valdara.final.table.0", home = "valdara.final.home.0";
            bool Outside() => Reader.IsGameplay && !Motor.IsLocked && director.IsCameraSafe &&
                              !director.CinematicActive && director.Target == ElBosque.Cameras.CameraDirector.Mode.Iso;
            bool Control() => InNara() && !Motor.IsLocked && Reader.IsGameplay;
            var journey = Journey;
            Vector3 porch = Spot(door).InteractionPoint;
            yield return Act(door);
            if (blocked) yield break;
            yield return WaitFor(() => journey.Hugging || H(J.Visited), 9);
            Check(InNara() && Motor.IsLocked && journey.Hugging && !journey.TableShot,
                "E02 · abrazo de Alma en la antesala TER, todavía sin el plano de la mesa");
            if (journey.Hugging) yield return Photo("epilogo-00a-abrazo");
            yield return WaitFor(() => H(J.Visited) && Control() && !journey.Crossing, 7);
            var seat = journey.transform.Find("Epílogo/Sitio de Alma en la mesa");
            var alma = journey.transform.Find("Epílogo/Alma");
            if (!Check(H(J.Visited) && Control() && seat && alma && alma.gameObject.activeInHierarchy && journey.AlmaWalking,
                       "E02 · Alma llega a la puerta y empieza a caminar")) { blocked = true; yield break; }
            Vector3 arrival = Motor.transform.position;
            yield return Wait(.98f);
            Vector3 startAlma = alma.position;
            yield return Wait(.4f);
            Check(Flat(alma.position - startAlma).magnitude < .06f && !Ready(table) && !Ready(home),
                  "E02 · Alma espera en el recibidor y las dos conversaciones siguen cerradas");
            yield return Travel(arrival + Vector3.forward * 1.05f, .16f);
            if (blocked) yield break;
            yield return WaitFor(() => Flat(alma.position - startAlma).magnitude > .48f, 4);
            yield return Photo("epilogo-00b-recibidor");
            Vector3 savedCat = Motor.transform.position;
            Vector3 savedAlma = alma.position;
            Check(Flat(savedAlma - startAlma).magnitude > .4f && Flat(savedAlma - seat.position).magnitude > .5f,
                  "E02 · el paseo avanza con el mando y aún no llega a Nara");
            yield return Reload("Dentro de la casa de Nara · paseo con Alma");
            if (blocked) yield break;
            journey = Journey;
            seat = journey.transform.Find("Epílogo/Sitio de Alma en la mesa");
            alma = journey.transform.Find("Epílogo/Alma");
            if (!Check(Control() && journey.AlmaWalking && !journey.Hugging && H(J.Visited) && !H(J.Shared) &&
                       Flat(Motor.transform.position - savedCat).magnitude < .2f && alma && seat &&
                       Flat(alma.position - startAlma).magnitude + .1f >= Flat(savedAlma - startAlma).magnitude &&
                       Flat(alma.position - seat.position).magnitude > .35f,
                       "E02 · al cargar se mantienen la antesala, el avance de Alma y el mando")) { blocked = true; yield break; }

            // Salir durante la visita conserva el avance. Se vuelve por el mismo umbral con el mando.
            var exit = Spot(door);
            if (!Check(exit && exit.Prompt == "Volver a la aldea" && Ready(door),
                       "E02 · el recibidor ofrece un tirador para volver")) { blocked = true; yield break; }
            yield return Act(door, walkOnly: true);
            if (blocked) yield break;
            yield return WaitFor(() => Outside() && !journey.Crossing, 8);
            if (!Check(Outside() && !journey.Crossing && H(J.Visited) && !H(J.Shared) &&
                       Flat(Motor.transform.position - porch).magnitude < 2.4f &&
                       Spot(door).Prompt == "Entrar en casa de Nara" && !Ready(table),
                       "E02 · el tirador devuelve al porche y Alma espera dentro")) { blocked = true; yield break; }
            Vector3 almaBeforeReturn = alma.position;
            yield return Act(door, walkOnly: true);
            if (blocked) yield break;
            yield return WaitFor(() => Control() && !journey.Crossing, 8);
            if (!Check(Control() && !journey.Crossing && !journey.Hugging && journey.AlmaWalking &&
                       Flat(alma.position - almaBeforeReturn).magnitude < .1f &&
                       !H(J.Shared) && !Ready(table),
                       "E02 · volver por la puerta conserva el paseo sin repetir el abrazo")) { blocked = true; yield break; }

            // El único salto de la visita fue el del barrio de Timo hasta el porche exterior.
            yield return Travel(seat.position + new Vector3(-1.10f, 0, -.93f), .16f);
            if (blocked) yield break;
            yield return WaitFor(() => !journey.AlmaWalking, 7);
            if (!Check(!journey.AlmaWalking && Control() && Flat(alma.position - startAlma).magnitude > .5f &&
                       Flat(alma.position - seat.position).magnitude < .15f && Ready(table) && !journey.TableShot,
                       "E02 · Alma camina con el jugador hasta la mesa")) { blocked = true; yield break; }
            yield return Use(Spot(table));
            if (blocked) yield break;
            yield return WaitFor(() => talk.IsRunning && journey.TableShot, 3);
            var nara = journey.transform.Find("Epílogo/Nara en casa");
            bool InFrame(Transform actor)
            {
                if (!actor) return false;
                var p = View.WorldToViewportPoint(actor.position + Vector3.up * .71f);
                return p.z > 0 && p.x > .04f && p.x < .96f && p.y > .25f && p.y < .95f;
            }
            Check(talk.IsRunning && journey.TableShot && InNara() && InFrame(nara) && InFrame(alma),
                  "E02 · el plano cercano de las dos empieza al reunirse en la mesa");
            yield return Photo("epilogo-01-mesa");
            yield return Lines();
            Check(H(J.Shared) && spoken.Any(s => s.Contains("seguir el camino hasta el final")), "E02 · dos tazas en la mesa de Nara");
            yield return WaitFor(Control, 4);
            yield return Act(home, walkOnly: true);
            if (blocked) yield break;
            yield return WaitFor(() => H(J.Ended) && Outside() && !journey.Crossing, 8);
            Check(H(J.Ended) && spoken.Any(s => s.Contains("Ahora puedo")), "E03 · un hogar con puertas abiertas");
            yield return WaitFor(() => Objective().Contains("caminos siguen abiertos"), 2);
            Check(Objective().Contains("caminos siguen abiertos") && Outside() &&
                  Flat(Motor.transform.position - porch).magnitude < 2.4f, "Vuelta a la exploración libre en ISO");
            yield return Wait(.5f);
            yield return Photo("epilogo-02-paseo");
            yield return Reload("Paseo libre junto a casa de Nara");
            if (blocked) yield break;
            Check(H(J.Ended) && Outside() && Flat(Motor.transform.position - porch).magnitude < 2.4f &&
                  !Ready(table) && !Ready(home) && Ready(door), "E03 · al cargar se conserva el paseo libre junto al umbral");
        }

        IEnumerator EnterCabin()
        {
            // Desde el arco norte, Near encuentra suelo al otro lado del muro de la ventana. Llega al porche
            // y deja que el mando abra la puerta, atraviese el umbral y llegue a la mesa por dentro.
            var door = Spot("valdara.casa.puerta") as Door;
            if (!door) { Stop("Falta la puerta de la cabaña"); yield break; }
            Vector3 sill = door.transform.position;
            Vector3 porch = sill + Vector3.back * .72f + Vector3.up * .05f;
            if (!Motor.IsSpaceFree(porch)) { Stop("El porche de la cabaña está ocupado"); yield break; }
            Motor.Teleport(porch, Quaternion.identity);
            Physics.SyncTransforms();
            Log("Llegada al porche de Brumo");
            yield return Frames(3);
            if (!door.IsOpen)
            {
                yield return Use(door);
                if (blocked) yield break;
                yield return Wait(.48f);
            }
            if (!Check(door.IsOpen, "La puerta de la cabaña está abierta")) { blocked = true; yield break; }
            yield return Travel(sill + Vector3.forward * .95f, .16f);
            if (blocked) yield break;
            yield return WaitFor(InsideCabin, 5);
            if (!Check(InsideCabin(), "El gato entra por la puerta y la cámara pasa a tercera persona")) blocked = true;
        }

        void CheckShutters(string moment)
        {
            var shutters = FindAnyObjectByType<GuestShutters>(FindObjectsInactive.Include);
            string prompt = shutters ? shutters.Prompt : null;
            Check(prompt == "Abrir los postigos" || prompt == "Cerrar los postigos",
                  "E01 · la ventana permite usar los postigos " + moment + " · «" + (prompt ?? "sin ventana") + "»");
        }

        void CheckDawn(string moment)
        {
            var light = FindAnyObjectByType<TimeOfDay>();
            Check(light && light.Current == TimeOfDay.Phase.Dawn && light.PesosDeFase.z > .99f &&
                  light.Solar && light.Solar.enabled && light.SunIntensity > 0f, "Valdara tiene luz de amanecer " + moment);
        }

        IEnumerator PlayEpilogue()
        {
            ElBosque.Vfx.Vfx.ReducedMotion = false;
            yield return Act(J.HeartGate);
            // El propio vuelo bloquea al gato. Esperar aquí el control perdería los primeros planos.
            yield return Travelled("Valdara", waitForControl: false);
            if (blocked) yield break;
            var flight = FindObjectsByType<VillageFlyover>(FindObjectsInactive.Include).FirstOrDefault(f => f.name == "Amanecer sobre Valdara");
            yield return WaitFor(() => flight && flight.IsPlaying, 6);
            if (!Check(flight && flight.IsPlaying, "C13.06 · empieza el amanecer sobre Valdara")) yield break;
            CheckDawn("durante el vuelo");
            Vector3 previous = View.transform.position;
            foreach (float at in new[] { 4f, 10f, 16f })
            {
                yield return WaitFor(() => !flight || !flight.IsPlaying || flight.FlightTime >= at, 60);
                if (!Check(flight && flight.IsPlaying && flight.FlightTime >= at &&
                           Vector3.Distance(previous, View.transform.position) > 1f, $"El vuelo avanza hasta el plano de {at:F0} s")) yield break;
                previous = View.transform.position;
                yield return Photo("amanecer-" + at.ToString("00"));
            }
            yield return WaitFor(() => !flight || !flight.IsPlaying || flight.FlightTime >= flight.Seconds - .5f, 60);
            if (!Check(flight && flight.IsPlaying && flight.FlightTime >= flight.Seconds - .5f, "El vuelo llega al último medio segundo")) yield break;
            yield return WaitFor(() => !flight.IsPlaying && !Motor.IsLocked && director.IsCameraSafe && Reader.IsGameplay, 6);
            if (!Check(GameState.IsConsumed(J.DawnSeen) && !flight.IsPlaying && !Motor.IsLocked && director.IsCameraSafe &&
                       Reader.IsGameplay, "El amanecer termina y devuelve el control al gato")) yield break;
            Check(Objective().Contains("cierre"), "Semanas después · «" + Objective() + "»");
            yield return EnterCabin();
            if (blocked) yield break;
            yield return Act("valdara.final.hinge.0", walkOnly: true);
            if (blocked) yield break;
            Check(H(J.Hinge), "E01 · el cierre de la cabaña");
            CheckShutters("tras reparar el cierre");
            yield return Act("valdara.final.letter.0", walkOnly: true);
            if (blocked) yield break;
            Check(InsideCabin(), "La carta se escribe dentro de la cabaña");
            yield return Photo("epilogo-00-carta");
            Check(H(J.Letter) && spoken.Any(s => s.Contains("Falta alguien que la lleve")), "E01 · la carta para Alma");
            yield return Act("valdara.final.messenger.0");
            Check(H(J.Sent), "E01 · Timo lleva la carta por el camino exterior");
            yield return Reload("La carta toma el camino exterior");
            Check(GameState.IsConsumed(J.DawnSeen) && !FindObjectsByType<VillageFlyover>(FindObjectsInactive.Exclude)
                .Any(f => f.name == "Amanecer sobre Valdara"), "Al cargar, el amanecer sigue visto y el vuelo está apagado");
            Check(H(J.Sent) && Ready("valdara.final.visit.0"), "Cargar conserva la carta enviada");
            CheckDawn("tras recargar la carta enviada");
            CheckShutters("tras recargar la carta enviada");
            yield return VisitNara();
            if (blocked || !H(J.Ended)) yield break;
            yield return SaveAs("Un hogar con puertas abiertas", "r7-epilogo.json");
            // Movimiento reducido: la misma partida, sin vuelo; un fundido con los nombres.
            ElBosque.Vfx.Vfx.ReducedMotion = true;
            yield return LoadCopy(startSave, "epílogo con movimiento reducido");
            yield return Act(J.HeartGate);
            yield return Travelled("Valdara", waitForControl: false);
            if (blocked) yield break;
            var quiet = FindObjectsByType<VillageFlyover>(FindObjectsInactive.Include).FirstOrDefault(f => f.name == "Amanecer sobre Valdara");
            var quietJourney = Journey;
            // La llegada también oscurece la pantalla durante un cuarto de segundo. Comprueba el fundido del amanecer después.
            yield return new WaitForSecondsRealtime(.75f);
            yield return WaitFor(() => quietJourney.Crossing && director.OverlayFade >= .99f, 4);
            Check(GameState.IsConsumed(J.DawnSeen) && quietJourney.Crossing && director.OverlayFade >= .99f && Motor.IsLocked &&
                  quiet && !quiet.isActiveAndEnabled && !quiet.IsPlaying, "Movimiento reducido · fundido del amanecer sin vuelo");
            yield return WaitFor(() => !quietJourney.Crossing && !Motor.IsLocked && director.IsCameraSafe && Reader.IsGameplay, 6);
            Check(!quietJourney.Crossing && !Motor.IsLocked && director.IsCameraSafe && Reader.IsGameplay &&
                  director.OverlayFade <= .01f && Objective().Contains("cierre"), "El fundido devuelve la vista, el mando y el objetivo de la cabaña");
            CheckDawn("al terminar el fundido con movimiento reducido");
            yield return Photo("amanecer-sin-vuelo");
        }
    }
}
#endif
