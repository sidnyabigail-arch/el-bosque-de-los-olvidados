#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.RegularExpressions;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Recorrido espacial de Valdara (rediseño v4) con el mando virtual: puente A roto y reparado, puente
    /// B hasta la biblioteca, pasarela C abierta o cubierta según la elección y rodeo por el puente D
    /// hasta el patio del molino, la noche en la casa de Pip (cerradura, combate, desaparición y
    /// amanecer), la entrada al molino en TER y la vuelta a ISO, la rueda antes y después de restaurar
    /// y el guardado de una partida hecha con otro plano. La partida del jugador se copia al empezar y
    /// se restaura al acabar. Uso en Play mode con Valdara recién abierta:
    /// <c>ElBosque.DevTools.P07SelfTest.Run("atajo");</c> o <c>Run("deposito")</c>.
    /// </summary>
    public class P07SelfTest : SandboxSelfTest
    {
        static string choice = "atajo";

        CameraDirector director;
        SaveSystem saves;
        DialogueRunner runner;
        RestPoint bed;
        InspectionPoint lockPoint;
        EncounterController nightEncounter;
        string backup;

        protected override string Title => $"P07 Valdara ({choice})";

        public static void Run(string protect)
        {
            choice = protect;
            Launch<P07SelfTest>();
        }

        protected override IEnumerator Checks()
        {
            Bind();
            BackUpPlayerSave();
            // La bienvenida se prueba aparte: aquí se da por vista, o al cruzar el arco andando tomaría la cámara y el control.
            GameState.TryConsume("bienvenida_valdara");
            // Y con ella el corto de Pip y el carrete, que empieza al acabarla: queda su resultado.
            foreach (Cutscene cutscene in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if (cutscene.PlayWhen == "bienvenida_valdara") cutscene.Resolve();
            try
            {
                yield return CheckArrivalBridge();
                yield return CheckLibraryBridge();
                yield return PrepareEvening();
                if (choice == "atajo") yield return CheckNight();
                else yield return SkipNight();
                yield return CheckMillRoutes();
                yield return CheckMill();
                yield return CheckOldLayoutSave();
            }
            finally
            {
                RestorePlayerSave();
            }
        }

        void Bind()
        {
            Rebind();
            director = FindAnyObjectByType<CameraDirector>();
            saves = FindAnyObjectByType<SaveSystem>();
            runner = FindAnyObjectByType<DialogueRunner>();
            bed = FindAnyObjectByType<RestPoint>();
            lockPoint = FindObjectsByType<InspectionPoint>(FindObjectsInactive.Include).First(p => p.PersistentId == "valdara.cerradura_pip");
            nightEncounter = FindObjectsByType<EncounterController>(FindObjectsInactive.Include).First(e => e.PersistentId == "valdara.encuentro_noche");
        }

        // ---------- partida del jugador ----------

        void BackUpPlayerSave()
        {
            backup = saves.FilePath + ".respaldo-p07";
            if (saves.HasSave) File.Copy(saves.FilePath, backup, true);
            else backup = null;
        }

        void RestorePlayerSave()
        {
            if (backup != null)
            {
                File.Copy(backup, saves.FilePath, true);
                File.Delete(backup);
            }
            else saves.DeleteSave();
        }

        // ---------- puentes ----------

        IEnumerator CheckArrivalBridge()
        {
            // Esta orilla ya está dentro del disparador del sendero que se borra.
            // Hay que recuperar el mando para probar la colisión y pulsar ante la primera tabla.
            var disappearance = FindObjectsByType<Cutscene>().Single(c => c.PersistentId == "valdara.corto_camino_borrado");
            var approach = new Vector3(-5f, 0f, -34f);
            Teleport(approach, 0f);
            yield return WaitFor(() => disappearance.HasPlayed && !Cutscene.AnyPlaying && Reader.IsGameplay, 14f);
            Expect(disappearance.HasPlayed && !Cutscene.AnyPlaying && Reader.IsGameplay,
                "El camino se borra y devuelve el mando antes de probar el puente");
            yield return Walk(Vector3.forward, 2.5f);
            float stoppedAt = Motor.transform.position.z;
            Expect(stoppedAt > approach.z + .5f && stoppedAt < -30f,
                $"El gato avanza hasta el hueco del puente A roto y no atraviesa la colisión (z = {stoppedAt:0.0})");

            // La segunda tabla aparece después de hablar con Mora y está dentro del encuentro de la Corteza del claro
            // del mojón: al llegar, la cámara pasa a isométrica y hasta que acaba la transición no se puede recoger.
            GameState.SetFlag("mora_entrada");
            // Esta regresión mide la colisión de las tablas; la primera partida cubre la presentación del mojón.
            var introduction = FindObjectsByType<Cutscene>(FindObjectsInactive.Include)
                .First(c => c.PersistentId == "valdara.corto_sale_corteza");
            introduction.Resolve();
            yield return Frames(2);
            foreach (string id in new[] { "valdara.tabla_1", "valdara.tabla_2" })
            {
                Pickup plank = FindObjectsByType<Pickup>().First(p => p.PersistentId == id);
                Teleport(plank.transform.position + Vector3.back * 0.6f, 0f);
                yield return Frames(4);
                yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay
                    && Same(Interactor.Current, plank) && Interactor.CurrentAvailability == Availability.Ready, 4f);
                var prompt = Describe(Interactor.Current);
                var availability = Interactor.CurrentAvailability;
                var context = Reader.Context;
                if (Same(Interactor.Current, plank) && availability == Availability.Ready)
                    yield return Press(GamepadButton.South);
                yield return Frames(2);
                Expect(GameState.IsConsumed(id), $"Se recoge {id} con el mando (foco {prompt}, {availability}, {context})");
            }

            RepairSpot bridge = FindObjectsByType<RepairSpot>().First(r => r.PersistentId == "valdara.puente_arroyo");
            Teleport(new Vector3(bridge.InteractionPoint.x, 0f, bridge.InteractionPoint.z - 0.6f), 0f);
            yield return Frames(4);
            // Desde el claro (la segunda tabla está dentro del encuentro de la Corteza) la cámara y el contexto tardan en volver.
            yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay && Same(Interactor.Current, bridge), 6f);
            string before = $"{Describe(Interactor.Current)}, {Interactor.CurrentAvailability} {Interactor.BlockedReason}, {director.Target}, {Reader.Context}";
            yield return HoldState(new GamepadState().WithButton(GamepadButton.South), 1.4f);
            // Reparar es ahora el corto «Las tablas del puente» (C01.02, SandboxBuilder.Puente.cs): empieza al reparar y se
            // deja verlo entero; el control vuelve al acabar.
            Cutscene film = FindObjectsByType<Cutscene>(FindObjectsInactive.Include).FirstOrDefault(c => c.PersistentId == "valdara.corto_puente");
            yield return WaitFor(() => GameState.IsConsumed("valdara.puente_arroyo") && (film == null || (film.HasPlayed && !film.IsPlaying)) && Reader.IsGameplay, 40f);
            Expect(GameState.IsConsumed("valdara.puente_arroyo") && (film == null || (film.HasPlayed && !film.IsPlaying)),
                $"Se repara el puente A con su corto (antes: {before}; corto {(film == null ? "no está" : film.HasPlayed ? (film.IsPlaying ? "en marcha" : "visto") : "sin ver")})");

            yield return Walk(Vector3.forward, 4.5f);
            Vector3 p = Motor.transform.position;
            Expect(p.z > -27.6f && p.y > -0.1f, $"Reparado, se cruza el puente A y el arco a pie (z = {p.z:0.0}, y = {p.y:0.00})");
        }

        IEnumerator CheckLibraryBridge()
        {
            // De la orilla de la aldea al porche del árbol, por el puente B.
            Teleport(new Vector3(-25.9f, 0f, 26.8f), -60f);
            yield return Frames(3);
            yield return WalkTo(new Vector3(-33.2f, 0f, 30.7f), 6f);
            yield return WalkTo(new Vector3(-37f, 0f, 31.4f), 5f);
            yield return WalkTo(new Vector3(-41.5f, 0f, 33.2f), 5f);
            // El sendero llega de lado al árbol. Rodear la barandilla por el pie de escalera,
            // como en la partida, antes de pedir subir el tramo central en dirección a la puerta.
            var entry = FindObjectsByType<LibraryPassage>().Single(p => p.PersistentId == "valdara.biblioteca.entrada");
            var threshold = entry.transform;
            yield return WalkTo(threshold.TransformPoint(new Vector3(0f, 0f, -5.45f)), 5f);
            yield return WalkTo(threshold.TransformPoint(new Vector3(0f, 0f, -2.75f)), 5f);
            var landing = threshold.TransformPoint(new Vector3(0f, 0f, -1f));
            yield return WalkTo(landing, 4f);
            yield return WaitFor(() => Same(Interactor.Current, entry), 2f);
            Vector3 position = Motor.transform.position;
            Expect(Vector2.Distance(new Vector2(landing.x, landing.z), new Vector2(position.x, position.z)) < 1f
                && Same(Interactor.Current, entry),
                $"Por el puente B se sube al descansillo y se ofrece entrar a la biblioteca ({position}, foco {Describe(Interactor.Current)})");
        }

        // ---------- tarde, noche y amanecer ----------

        IEnumerator PrepareEvening()
        {
            GameState.SetFlag("llegada_plaza");
            Expect(NightSequence.Current == NightSequence.Step.Evening && bed.GetAvailability(Interactor, out _) == Availability.Blocked,
                "La cama de Valdara permanece bloqueada de día");
            WitnessBox box = FindAnyObjectByType<WitnessBox>();
            // En Valdara la cinta la da Pip al colgar el farol en la cabaña: se toma la que espera la caja de testigos.
            var ribbon = (ItemDefinition)typeof(WitnessBox).GetField("proofItem", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(box);
            Inventory.Add(ribbon, 1);
            var boxFilm = FindObjectsByType<Cutscene>().Single(c => c.PersistentId == NightSequence.RibbonFilm);
            var pos = box.InteractionPoint;
            Teleport(new Vector3(pos.x, box.transform.position.y, pos.z - .75f), 0f);
            yield return Frames(3);
            box.Interact(Interactor);
            yield return WaitFor(() => boxFilm.CurrentTime > .6f, 6f);
            Expect(boxFilm.IsPlaying, "Registrar la cinta inicia el corto desde la caja");
            if (choice == "deposito") yield return Press(GamepadButton.East);
            yield return WaitFor(() => boxFilm.HasPlayed && !boxFilm.IsPlaying, 18f);
            Expect(GameState.HasFlag("noche") && !GameState.HasFlag(NightSequence.WakeFlag)
                && bed.GetAvailability(Interactor, out _) == Availability.Blocked, "Anochece al ver u omitir la caja; falta elegir antes de dormir");
            if (choice == "atajo")
            {
                // Un guardado anterior podía haber visto la caja sin cambiar de fase.
                GameState.SetValue("noche/paso", 0f);
                GameState.SetFlag("noche", false);
                yield return ReloadNight("Caja registrada sin anochecer");
                Expect(NightSequence.Current == NightSequence.Step.Night && !AnchorNetwork.HasChoice,
                    "Cargar la cinta registrada recupera la elección pendiente");
            }
            // Se prepara el fragmento que deja la Corteza; desde aquí se usa la misma interacción que en partida.
            var fragment = FindObjectsByType<Pickup>(FindObjectsInactive.Include).Single(p => p.PersistentId == "valdara.fragmento_corteza");
            fragment.Interact(Interactor);
            var station = FindAnyObjectByType<SoporteDeLaPlaza>();
            var panel = FindAnyObjectByType<AnchorChoiceView>();
            var siteId = "valdara.ancla_" + choice;
            var film = FindObjectsByType<Cutscene>(FindObjectsInactive.Include).Single(c => c.PersistentId == siteId + ".corto");
            yield return Approach(station.InteractionPoint, CameraDirector.Mode.Iso, .82f);
            yield return WaitFor(() => Reader.IsGameplay && !Cutscene.AnyPlaying && Same(Interactor.Current, station), 5f);
            yield return Press(GamepadButton.South);
            Expect(panel.IsOpen && !AnchorNetwork.HasChoice && Inventory.Count(fragment.Item) == 1,
                "El pozo muestra las dos fichas y abrirlas conserva el fragmento");
            yield return Press(GamepadButton.East);
            Expect(!panel.IsOpen && !AnchorNetwork.HasChoice, "Se puede volver sin elegir");
            yield return Press(GamepadButton.South);
            if (choice == "deposito") yield return Press(GamepadButton.DpadDown);
            Expect(panel.Site != null && panel.Site.PersistentId == siteId, "El mando selecciona el destino en el pozo");
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => film.HasPlayed && !Cutscene.AnyPlaying && Reader.IsGameplay, 15f);
            Expect(film.HasPlayed && AnchorNetwork.Chosen != null && AnchorNetwork.Chosen.PersistentId == siteId
                && Inventory.Count(fragment.Item) == 0, $"El fragmento se coloca una vez y el corto de {choice} devuelve el mando");
            Expect(GameState.HasFlag("prueba_cinta_preservada") && station.GetAvailability(Interactor, out _) == Availability.Hidden,
                $"Tarde preparada: cinta registrada y {choice} elegido");
            Expect(ValdaraGuide.Current().Target == "valdara.cama" && !GameState.HasFlag(NightSequence.WakeFlag)
                && lockPoint.GetAvailability(Interactor, out _) == Availability.Hidden,
                "Confirmar el arraigo señala la cama y mantiene cerrada la inspección");
            if (choice == "deposito")
            {
                GameState.SetValue("noche/paso", 0f);
                GameState.SetFlag("noche", false);
                yield return ReloadNight("Elección confirmada antes del cambio de fase");
                Expect(AnchorNetwork.HasChoice && ValdaraGuide.Current().Target == "valdara.cama"
                    && bed.GetAvailability(Interactor, out _) == Availability.Ready, "La elección antigua permite dormir al cargar");
            }
            Transform helper = GameObject.Find("Mundo/Sector de Pip").transform.Find("Pip");
            Expect(helper.GetComponents<ScriptedWalk>().Length == 1 && helper.GetComponent<Talker>().Conversation.name == "Pip_PideAyuda",
                "Solo hay una escolta de Pip en Valdara, con su conversación de la cabaña");
            yield return Frames(2);
        }

        IEnumerator ReloadNight(string label)
        {
            saves.RequestSave(label);
            yield return WaitFor(() => !saves.SavePending, 6f);
            bool saved = saves.HasSave && saves.LastLabel == label;
            Expect(saved && saves.Load(), "Guardado y carga del tramo: " + label);
            yield return Frames(6);
            Bind();
        }

        IEnumerator CheckNightEscort()
        {
            Transform Pip() => GameObject.Find("Mundo/Sector de Pip").transform.Find("Pip");
            yield return ReloadNight("Antes de atender la llamada de Pip");
            var pip = Pip();
            var door = GameObject.Find("Cabaña de Brumo").transform.Find("Pip pide ayuda");
            Expect(GameState.HasFlag(NightSequence.WakeFlag) && Vector3.Distance(pip.position, door.position) < .2f
                && bed.GetAvailability(Interactor, out _) == Availability.Blocked, "Cargar al despertar devuelve a Pip a la cabaña y la cama no repite los golpes");
            var lamp = pip.GetComponentsInChildren<Light>(true).FirstOrDefault(l => l.name == "Cristal");
            Expect(lamp && lamp.isActiveAndEnabled && lamp.transform.IsChildOf(pip), "El farol viaja en la mano de Pip");
            var talker = pip.GetComponent<Talker>();
            var pos = talker.InteractionPoint;
            Teleport(new Vector3(pos.x, pip.position.y, pos.z - .75f), 0f);
            yield return Frames(4);
            talker.Interact(Interactor);
            yield return WaitFor(() => runner.IsRunning, 3f);
            for (int i = 0; i < 10 && runner.IsRunning; i++) yield return Press(GamepadButton.South);
            yield return WaitFor(() => Reader.IsGameplay && !Cutscene.AnyPlaying, 5f);
            Expect(GameState.HasFlag(NightSequence.HelpFlag) && !GameState.HasFlag(NightSequence.DoorFlag), "Escuchar a Pip inicia la escolta sin abrir la cerradura");
            Teleport(new Vector3(0f, 0f, -12f), 0f);
            yield return WaitFor(() => GameState.GetValue("valdara/pip_paso_noche", -1f) >= 1f, 14f);
            Vector3 waiting = pip.position;
            yield return Wait(15f);
            Expect(Vector3.Distance(waiting, pip.position) < .16f && !GameState.HasFlag(NightSequence.DoorFlag),
                "Pip espera en el cruce aunque el jugador se aleje");
            yield return ReloadNight("Pip esperando en el cruce");
            pip = Pip();
            Expect(Vector3.Distance(waiting, pip.position) < .25f && !GameState.HasFlag(NightSequence.DoorFlag), "Cargar conserva el cruce de la escolta");
            Vector3 porch = lockPoint.ActorPosition + Vector3.back * 1.5f;
            Teleport(porch, 0f);
            yield return WaitFor(() => GameState.HasFlag(NightSequence.DoorFlag), 85f);
            Expect(GameState.HasFlag(NightSequence.DoorFlag) && Vector3.Distance(pip.position, lockPoint.ActorPosition) < 1.4f,
                "Al adelantarse el gato, Pip alcanza el porche y libera la cerradura");
        }

        IEnumerator CheckNight()
        {
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            yield return Frames(3);
            yield return WaitFor(() => Cinematics.Playing, 3f);
            Expect(Cinematics.Playing, "Dormir arranca el corto de los tres golpes");
            yield return WaitFor(() => !Cinematics.Playing, 28f);
            Expect(director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe && Reader.Context == InputContext.Exploration, "Despertar devuelve el control en TER");
            Expect(NightSequence.Current == NightSequence.Step.Night, $"En la cabaña se duerme y empieza la noche ({NightSequence.Current})");
            Transform cabin = GameObject.Find("Cabaña de Brumo").transform;
            Expect(cabin.InverseTransformPoint(Motor.transform.position).magnitude < 2.4f, "Se despierta dentro de la cabaña (refugio)");

            Expect(Notebook.Objective.Contains("puerta de la cabaña"), "El despertar completo dirige a la puerta de la cabaña");
            yield return CheckNightEscort();
            yield return Approach(lockPoint.InteractionPoint, CameraDirector.Mode.Ter, 0.55f);
            Expect(Same(Interactor.Current, lockPoint) && director.Target == CameraDirector.Mode.Ter, $"En el porche de Pip (TER) se ofrece la cerradura: {Describe(Interactor.Current)}");
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ins && director.IsCameraSafe, 2.5f);
            Expect(director.Target == CameraDirector.Mode.Ins, "La cerradura se mira en INS");
            yield return Wait(1.4f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => runner.IsRunning, 3f);
            for (int i = 0; i < 6 && runner.IsRunning; i++) yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(NightSequence.Current == NightSequence.Step.Fight, $"Tras el diálogo empieza el combate ({NightSequence.Current})");

            yield return WaitFor(() => nightEncounter.Current == EncounterController.State.Active, 4f);
            Expect(nightEncounter.Current == EncounterController.State.Active && director.Target == CameraDirector.Mode.Iso,
                "El combate de la noche es en ISO delante del porche");
            foreach (Corteza corteza in GameObject.Find("Cortezas de la noche").GetComponentsInChildren<Corteza>())
                // Hasta vencerla: aguanta Corteza.Hits (5 desde el 2026-11-26), no 3.
                for (int i = 0; i < 4 * Corteza.Hits && corteza.Health.IsAlive; i++)
                {
                    corteza.Health.TakeHit(new Hit { Amount = 1 });
                    yield return Wait(0.2f);
                }
            yield return WaitFor(() => Cinematics.Playing, 2f);
            var fold = FindObjectsByType<Cutscene>().First(c => c.PersistentId == "valdara.corto_casa_plegada");
            yield return WaitFor(() => fold.CurrentTime > .55f, 4f);
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => !Cinematics.Playing, 5f);
            SectorVariant sector = GameObject.Find("Sector de Pip").GetComponent<SectorVariant>();
            Expect(sector.IsAffected && GameObject.Find("Casa de Pip") == null && GameObject.Find("Ala de la casa") == null
                && NightSequence.Current == NightSequence.Step.Displaced, "La casa entera (con su ala) se convierte en explanada y Pip desaparece");

            yield return WaitFor(() => !saves.SavePending, 4f);
            Expect(saves.LastLabel == "Tras la desaparición" && saves.Load(), "Se recarga el guardado posterior al pliegue");
            yield return Frames(6);
            Bind();
            Expect(Notebook.Objective == NightSequence.RetreatObjective, "El objetivo de retirada sobrevive a la carga");
            Teleport(GameObject.Find(NightSequence.RetreatPointName).transform.position, 270f);
            yield return WaitFor(() => Cinematics.Playing, 4f);
            Expect(Cinematics.Playing && NightSequence.Current == NightSequence.Step.Displaced, "Corto al retirarse a la plaza");
            yield return Wait(.8f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !Cinematics.Playing && !saves.SavePending, 6f);
            Expect(NightSequence.Current == NightSequence.Step.Dawn && AnchorNetwork.DawnResolved && saves.LastLabel == "Amanecer",
                "Omitir el amanecer en la plaza guarda y aplica el arraigo");

            InspectionPoint mark = FindObjectsByType<InspectionPoint>().First(p => p.PersistentId == "valdara.marca_explanada");
            yield return Approach(mark.InteractionPoint, CameraDirector.Mode.Iso);
            Expect(Same(Interactor.Current, mark), $"En la explanada hay una marca investigable: {Describe(Interactor.Current)}");
            var mora = FindObjectsByType<Talker>().First(t => t.Conversation != null && t.Conversation.name == "Mora_Plaza");
            var temas = mora.Conversation.Find("menu").choices;
            var solar = temas.First(c => c.target == "explanada");
            var buscar = temas.First(c => c.target == "buscar_marca");
            Expect(buscar.Available && !solar.Available, "Mora manda buscar la marca antes de verla");
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ins && director.IsCameraSafe, 3f);
            yield return Wait(1.5f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => mark.WasRead, 3f);
            Expect(mark.WasRead && solar.Available && !buscar.Available, "Al cerrar la inspección, Mora ofrece cotejar el solar y la cinta");

        }

        IEnumerator SkipNight()
        {
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => Cinematics.Playing, 4f);
            yield return Wait(.82f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !Cinematics.Playing && Reader.IsGameplay, 6f);
            Expect(GameState.HasFlag(NightSequence.WakeFlag) && !GameState.HasFlag(NightSequence.HelpFlag),
                "Omitir la cama devuelve el control con la llamada de Pip disponible.");
            bool prior = saves.HasSave && saves.LastLabel == "Antes de la noche";
            Expect(prior && saves.Load(), "Se carga el archivo escrito antes de empezar a dormir.");
            yield return Frames(8);
            Bind();
            Expect(!GameState.HasFlag(NightSequence.WakeFlag) && AnchorNetwork.HasChoice &&
                bed.GetAvailability(Interactor, out _) == Availability.Ready, "El guardado previo conserva el arraigo y no adelanta el despertar.");
            
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            yield return Frames(3);
            var sleep = FindObjectsByType<Cutscene>().First(c => c.PersistentId == "valdara.corto_tres_golpes");
            yield return WaitFor(() => sleep.CurrentTime > .55f, 5f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !Cinematics.Playing, 5f);
            Expect(NightSequence.Current == NightSequence.Step.Night && director.Target == CameraDirector.Mode.Ter && Reader.Context == InputContext.Exploration, "Omitir el despertar devuelve el mismo control en TER");
            Expect(Notebook.Objective.Contains("puerta de la cabaña"), "El despertar omitido dirige a la puerta de la cabaña");
            Expect(GameState.HasFlag(NightSequence.WakeFlag) && bed.GetAvailability(Interactor, out _) == Availability.Blocked,
                "Omitir el corto de dormir conserva la petición de ayuda y bloquea el segundo descanso");
            FindAnyObjectByType<NightSequence>().DebugSkipNight();
            yield return Frames(3);
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(NightSequence.Current == NightSequence.Step.Dawn && AnchorNetwork.DawnResolved, "Noche omitida: amanece y se aplica el arraigo");
        }

        // ---------- molino ----------

        IEnumerator CheckMillRoutes()
        {
            GameState.SetFlag("brumo_mapa");
            SectorVariant footbridge = GameObject.Find("Pasarela (variantes)").GetComponent<SectorVariant>();
            bool shortcut = choice == "atajo";
            Expect(footbridge.IsAffected != shortcut, shortcut ? "La pasarela protegida sigue abierta" : "Sin protegerla, las raíces cubren la pasarela");

            // Pasarela C: de la orilla de la aldea al patio del molino.
            Teleport(new Vector3(-18f, 0f, 36.6f), 0f);
            yield return Frames(3);
            yield return Walk(Vector3.forward, 4.5f);
            float z = Motor.transform.position.z;
            if (shortcut) Expect(z > 43.6f, $"Por la pasarela C se llega al patio del molino (z = {z:0.0})");
            else Expect(z < 39.5f, $"Con raíces, la pasarela C no deja pasar (z = {z:0.0})");

            // Puente D y la ribera, por detrás del molino, hasta el patio.
            Teleport(new Vector3(23.4f, 0f, 45.6f), -90f);
            yield return Frames(3);
            foreach (Vector3 point in new[] { new Vector3(13.8f, 0f, 45.6f), new Vector3(11f, 0f, 48.3f), new Vector3(6f, 0f, 52.4f), new Vector3(3f, 0f, 53.6f),
                new Vector3(-4f, 0f, 54.2f), new Vector3(-10f, 0f, 53.8f), new Vector3(-14.5f, 0f, 51.5f), new Vector3(-14.4f, 0f, 47f) })
                yield return WalkTo(point, 9f, run: true);
            Vector3 p = Motor.transform.position;
            Expect((p - new Vector3(-14.4f, p.y, 47f)).magnitude < 1f, $"Por el puente D y la ribera se llega a la puerta del molino ({p.x:0.0}, {p.z:0.0})");
        }

        IEnumerator CheckMill()
        {
            var millDoor = FindObjectsByType<Door>().Single(d => d.PersistentId == "valdara.molino.puerta");
            Expect(millDoor.GetAvailability(Interactor, out _) == Availability.Blocked,
                "Al amanecer, la puerta espera a que el mapa sitúe el canal");
            GameState.SetFlag("brumo_mapa");
            yield return Frames(3);
            var defense = FindObjectsByType<EncounterController>().Single(c => c.PersistentId == "valdara.molino.defensa");
            Teleport(defense.transform.position + Vector3.left * .85f, 90f);
            yield return WaitFor(() => defense.Current == EncounterController.State.Active, 4f);
            var root = GameObject.Find("Conexión bajo la puerta").GetComponent<ResonantConnection>();
            yield return Press(GamepadButton.North);
            Expect(root.IsRevealed && GameState.Reached("valdara.molino.raiz_del_canal") &&
                   !GameState.Reached("valdara.molino.defensa"), "El pulso muestra las raíces del canal y la defensa sigue en pie");
            var guardian = GameObject.Find("Corteza del canal").GetComponent<Corteza>();
            for (int n = 0; n < Corteza.Hits * 4 && guardian.Health.IsAlive; n++)
            {
                guardian.Health.TakeHit(new Hit { Amount = 1 });
                yield return Wait(.2f);
            }
            yield return WaitFor(() => GameState.Reached("valdara.molino.defensa") && !director.CombatActive, 5f);
            Expect(GameState.Reached("valdara.molino.defensa"), "La victoria abre el acceso al molino");
            // C03.01: antes de restaurar, la rueda gira sin agua y el canal está seco.
            Transform wheel = GameObject.Find("Molino/Rueda").transform;
            Quaternion before = wheel.localRotation;
            yield return Wait(0.5f);
            GameObject flume = GameObject.Find("Agua del canal");
            Expect(Quaternion.Angle(before, wheel.localRotation) > 3f && flume == null, "Antes de restaurar, la rueda gira con el canal seco");
            // Hay otros detalles examinables (la marca de tiza del arco): se busca el de la rueda.
            Examinable anomaly = FindObjectsByType<Examinable>().First(e => e.PersistentId == "valdara.molino.rueda_sin_agua");
            Vector3 spot = new Vector3(anomaly.InteractionPoint.x - 0.5f, 0f, anomaly.InteractionPoint.z + 0.5f);
            Teleport(spot, YawTowards(spot, anomaly.InteractionPoint));
            yield return Frames(4);
            Expect(Same(Interactor.Current, anomaly), $"Desde el patio se puede examinar la rueda: {Describe(Interactor.Current)}");
            yield return Press(GamepadButton.South);
            Expect(Notebook.Places.Any(place => place.Name == "Molino"), "Examinarla deja una anotación en el cuaderno");

            // La puerta (al oeste) abre al vestíbulo en TER; al salir al patio vuelve ISO.
            Door door = FindObjectsByType<Door>().First(d => d.PersistentId == "valdara.molino.puerta");
            Teleport(new Vector3(door.InteractionPoint.x - 0.7f, 0f, door.InteractionPoint.z), 90f);
            yield return Frames(4);
            yield return Press(GamepadButton.South);
            yield return Wait(0.6f);
            yield return Walk(Vector3.right, 1.6f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe, 3f);
            Expect(director.Target == CameraDirector.Mode.Ter && Motor.transform.position.x > -12.2f, $"Dentro del vestíbulo la cámara pasa a TER (x = {Motor.transform.position.x:0.0})");
            yield return Walk(Vector3.left, 2.6f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe, 3f);
            Expect(director.Target == CameraDirector.Mode.Iso && Motor.transform.position.x < -13f, "Al salir al patio vuelve ISO");

            // C03.04: restaurado el circuito, la compuerta se abre y el agua mueve la rueda.
            GameState.SetFlag("molino_restaurado");
            yield return Frames(3);
            before = wheel.localRotation;
            yield return Wait(0.5f);
            flume = GameObject.Find("Agua del canal");
            Expect(flume != null && flume.activeInHierarchy && Quaternion.Angle(before, wheel.localRotation) > 10f && GameObject.Find("Raíces en la rueda") == null,
                "Restaurado: el agua corre por el canal, cae sobre la rueda y esta gira sin raíces");
            Expect(GameObject.Find("Tablilla abierta") != null && GameObject.Find("Tablilla cerrada") == null, "La compuerta de la toma se abre");
        }

        // ---------- guardado ----------

        IEnumerator CheckOldLayoutSave()
        {
            Teleport(new Vector3(0f, 0f, -6f), 0f);
            yield return Frames(3);
            saves.RequestSave("Prueba P07");
            yield return WaitFor(() => !saves.SavePending, 3f);
            string json = File.ReadAllText(saves.FilePath);
            string layout = (string)typeof(SaveSystem).GetField("layout", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(saves);
            Expect(!string.IsNullOrEmpty(layout) && json.Contains($"\"layout\": \"{layout}\""), $"El guardado anota el plano de Valdara ({layout})");
            // Una partida del plano anterior, con el gato en una posición que ahora es agua.
            json = json.Replace($"\"layout\": \"{layout}\"", "\"layout\": \"\"");
            File.WriteAllText(saves.FilePath, Regex.Replace(json, "\"position\": \\{[^}]*\\}", "\"position\": { \"x\": -20.0, \"y\": 0.0, \"z\": 40.6 }"));
            Expect(saves.Load(), "Se carga una partida guardada con el plano anterior");
            yield return Frames(6);
            Bind();
            Vector3 p = Motor.transform.position;
            // El punto seguro que toca: el último de la lista cuyo hito se alcanzó.
            var fallbacks = (SaveSystem.Fallback[])typeof(SaveSystem).GetField("fallbacks", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(saves);
            Transform expected = fallbacks.Last(f => f.point != null && (string.IsNullOrEmpty(f.flag) || GameState.Reached(f.flag))).point;
            Expect((p - expected.position).magnitude < 0.5f, $"Reaparece en el punto seguro de su progreso ({expected.name}), no en el agua ({p.x:0.0}, {p.z:0.0})");
        }

        // ---------- movimiento ----------

        IEnumerator Walk(Vector3 world, float seconds, bool run = false)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                var state = new GamepadState { leftStick = StickFor(world) };
                if (run) state = state.WithButton(GamepadButton.LeftStick);
                InputSystem.QueueStateEvent(Pad, state);
                yield return null;
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return Frames(2);
        }

        IEnumerator WalkTo(Vector3 target, float timeout, bool run = false)
        {
            for (float t = 0f; t < timeout; t += Time.deltaTime)
            {
                Vector3 d = target - Motor.transform.position;
                d.y = 0f;
                if (d.magnitude < 0.45f) break;
                var state = new GamepadState { leftStick = StickFor(d.normalized) };
                if (run) state = state.WithButton(GamepadButton.LeftStick);
                InputSystem.QueueStateEvent(Pad, state);
                yield return null;
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return Frames(2);
        }

        IEnumerator Approach(Vector3 point, CameraDirector.Mode expectedMode, float distance = 0.75f)
        {
            Teleport(new Vector3(point.x, 0f, point.z - distance), 0f);
            yield return Frames(2);
            yield return WaitFor(() => director.Target == expectedMode && director.IsCameraSafe, 2.5f);
            yield return Frames(3);
        }
    }
}
#endif
