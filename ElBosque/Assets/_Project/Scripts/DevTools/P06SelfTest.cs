#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.Linq;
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
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Aceptación de P06 (§13.1, §12.2–12.6): la noche sigue su orden, la cerradura se puede repetir
    /// hasta ver la pista, el primer ataque espera a la cámara, morir en el combate no repite la
    /// inspección, omitir la desaparición no pierde nada y guardar y cargar conserva arraigo, cinta y
    /// variante. Borra el guardado del sandbox al empezar.
    /// Uso en Play mode: <c>ElBosque.DevTools.P06SelfTest.Run();</c>
    /// </summary>
    public class P06SelfTest : SandboxSelfTest
    {
        CameraDirector director;
        SaveSystem saves;
        DialogueRunner runner;
        RestPoint bed;
        InspectionPoint lockPoint;
        EncounterController encounter;
        TimeOfDay time;

        static string chosenSite;

        protected override string Title => $"P06 ({chosenSite})";

        public static void Run(string site = "atajo")
        {
            if (site != "atajo" && site != "deposito") throw new System.ArgumentException(nameof(site));
            chosenSite = site;
            Launch<P06SelfTest>();
        }

        protected override IEnumerator Checks()
        {
            Bind();
            saves.DeleteSave();

            yield return PrepareEvening();
            yield return CheckSleep();
            yield return CheckLock();
            yield return CheckFightAndRetry();
            yield return CheckLoadBeforeFight();
            yield return CheckDisplacementSkip();
            yield return CheckDawnAndLoad();
        }

        void Bind()
        {
            Rebind();
            director = FindAnyObjectByType<CameraDirector>();
            saves = FindAnyObjectByType<SaveSystem>();
            runner = FindAnyObjectByType<DialogueRunner>();
            bed = FindAnyObjectByType<RestPoint>();
            time = FindAnyObjectByType<TimeOfDay>();
            // Incluye inactivos: tras la desaparición la casa (y su cerradura) ya no está activa.
            lockPoint = FindObjectsByType<InspectionPoint>(FindObjectsInactive.Include).First(p => p.PersistentId == "sandbox.cerradura_pip");
            encounter = FindObjectsByType<EncounterController>(FindObjectsInactive.Include).First(e => e.PersistentId == "sandbox.encuentro_noche");
        }

        IEnumerator PrepareEvening()
        {
            // La caja de testigos y el arraigo se prueban en P05: aquí se hacen por el camino corto.
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            Expect(Interactor.CurrentAvailability == Availability.Blocked && Interactor.BlockedReason?.Contains("cinta a salvo en su caja") == true, $"Pip no puede desaparecer antes de registrar la prueba: «{Interactor.BlockedReason}»");
            WitnessBox box = FindAnyObjectByType<WitnessBox>();
            Inventory.Add(GameObject.Find("Cinta violeta").GetComponent<Pickup>().Item, 1);
            box.Interact(Interactor);
            AnchorNetwork.TryActivate(FindObjectsByType<AnchorSite>().First(s => s.PersistentId == "sandbox.ancla_" + chosenSite));
            Expect(GameState.HasFlag("prueba_cinta_preservada") && AnchorNetwork.HasChoice, $"Tarde preparada: cinta registrada y {chosenSite} elegido");
        }

        IEnumerator CheckSleep()
        {
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(NightSequence.Current == NightSequence.Step.Night && saves.SavesWritten == 1 && saves.LastLabel == "Antes de la noche",
                $"Dormir guarda antes y empieza la noche ({NightSequence.Current}, guardado «{saves.LastLabel}»)");
            Expect(time.Current == TimeOfDay.Phase.Night && time.SunIntensity < 0.5f, "La luz pasa a la noche");
            var pip = GameObject.Find("Pip");
            Expect(pip != null && pip.GetComponent<ScriptedWalk>() == null && pip.GetComponent<Talker>().Conversation.name == "Pip_Puerta",
                "Pip aparece ante su puerta con el diálogo del Sandbox y sin escolta");
            Expect(Notebook.Objective == "Sigue los golpes hasta la puerta de Pip.", "El cuaderno dirige a la casa de Pip");
            yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
            Expect(Interactor.CurrentAvailability == Availability.Blocked, $"Durante la noche no se puede volver a dormir: «{Interactor.BlockedReason}»");
        }

        IEnumerator CheckLock()
        {
            yield return Approach(lockPoint.InteractionPoint, CameraDirector.Mode.Ter, 0.55f);
            Expect(Same(Interactor.Current, lockPoint) && director.Target == CameraDirector.Mode.Ter, $"En el porche (TER) se ofrece la cerradura: {Describe(Interactor.Current)}");

            // Cerrar antes de ver la pista: se puede volver a examinar y no avanza nada (§12.2).
            yield return Press(GamepadButton.South);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ins && director.IsCameraSafe, 2f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe, 2f);
            yield return Frames(3);
            Expect(!lockPoint.WasRead && NightSequence.Current == NightSequence.Step.Night && !runner.IsRunning && Same(Interactor.Current, lockPoint),
                "Cerrar la cerradura antes de leer no avanza la noche y se puede volver a examinar");

            yield return Press(GamepadButton.South);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ins && director.IsCameraSafe, 2f);
            yield return Wait(1.4f);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => runner.IsRunning, 3f);
            Expect(runner.IsRunning && director.IsCameraSafe && director.Target == CameraDirector.Mode.Ter, "El diálogo con Pip empieza cuando la cámara ya volvió de la inspección");
            for (int i = 0; i < 6 && runner.IsRunning; i++) yield return Press(GamepadButton.South);
            yield return Frames(3);
            Expect(NightSequence.Current == NightSequence.Step.Fight && GameObject.Find("Raíces que aíslan la casa") != null
                && saves.SavesWritten == 2 && saves.LastLabel == "Antes del combate",
                $"Tras el diálogo las raíces aíslan la casa y se guarda antes del combate («{saves.LastLabel}»)");
        }

        IEnumerator CheckFightAndRetry()
        {
            Health catHealth = Motor.GetComponent<Health>();
            float safeAt = -1f;
            bool damagedBeforeActive = false;
            for (float t = 0f; t < 3f && encounter.Current != EncounterController.State.Active; t += Time.deltaTime)
            {
                yield return null;
                if (catHealth.Current < catHealth.Max) damagedBeforeActive = true;
                if (safeAt < 0f && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe) safeAt = Time.time;
            }
            Expect(encounter.Current == EncounterController.State.Active && encounter.ActivatedAt >= safeAt - 0.001f && !damagedBeforeActive,
                "El combate empieza en ISO con la cámara estable y sin daño durante la transición");

            // Caer: se vuelve al punto de control sin repetir la cerradura ni el diálogo (§12.4).
            for (int i = 0; i < 3; i++)
            {
                catHealth.TakeHit(new Hit { Amount = 1 });
                yield return Wait(0.65f);
            }
            // La derrota se ve caer y se funde a negro antes de recolocar (CatMoves.Defeat).
            yield return WaitFor(() => encounter.Retries > 0, 3f);
            yield return Frames(3);
            Expect(encounter.Retries == 1 && lockPoint.WasRead && NightSequence.Current == NightSequence.Step.Fight && !runner.IsRunning,
                "Morir en el combate no repite la inspección ni el diálogo");
        }

        IEnumerator CheckLoadBeforeFight()
        {
            Expect(saves.Load(), "Se carga el guardado «Antes del combate»");
            yield return Frames(5);
            Bind();
            yield return Frames(3);
            Expect(NightSequence.Current == NightSequence.Step.Fight && lockPoint.WasRead && time.Current == TimeOfDay.Phase.Night,
                "Tras cargar: noche, cerradura ya leída y combate pendiente");
            Expect(GameState.HasFlag("prueba_cinta_preservada") && Notebook.Entries.Any(e => e.Evidence.Id == "cinta_pip" && e.Evidence.Provenance == Provenance.WitnessBox),
                "Tras cargar: la cinta sigue registrada en el cuaderno con su procedencia");
            Expect(AnchorNetwork.Chosen != null && AnchorNetwork.Chosen.PersistentId == "sandbox.ancla_" + chosenSite, "Tras cargar: el arraigo elegido se conserva");
        }

        IEnumerator CheckDisplacementSkip()
        {
            yield return WaitFor(() => encounter.Current == EncounterController.State.Active, 4f);
            foreach (Corteza corteza in GameObject.Find("Cortezas de la noche").GetComponentsInChildren<Corteza>())
            {
                // Hasta vencerla: aguanta Corteza.Hits (5 desde el 2026-11-26), no 3.
                for (int i = 0; i < 4 * Corteza.Hits && corteza.Health.IsAlive; i++)
                {
                    corteza.Health.TakeHit(new Hit { Amount = 1 });
                    yield return Wait(0.2f);
                }
            }
            yield return WaitFor(() => Cinematics.Playing, 2f);
            Expect(encounter.Current == EncounterController.State.Completed && Cinematics.Playing && Reader.Context == InputContext.Cinematic,
                "Al desarmar las dos Cortezas empieza la desaparición");
            yield return Wait(0.5f);
            yield return Press(GamepadButton.South);
            yield return Frames(3);
            SectorVariant sector = GameObject.Find("Sector de Pip").GetComponent<SectorVariant>();
            Expect(!Cinematics.Playing && sector.IsAffected && GameObject.Find("Pip") == null && NightSequence.Current == NightSequence.Step.Displaced
                && GameState.HasFlag("pip_desplazado"), "Omitir aplica el resultado: la casa es una explanada y Pip ya no está");
            Expect(Reader.Context == InputContext.Exploration && !Motor.IsLocked, "Tras omitir se devuelve el control");
            yield return WaitFor(() => !saves.SavePending, 3f);
            Expect(saves.LastLabel == "Tras la desaparición", $"Se guarda tras la desaparición («{saves.LastLabel}»)");
        }

        IEnumerator CheckDawnAndLoad()
        {
            if (chosenSite == "deposito")
            {
                // El estado y la escena reproducen la partida anterior al cambio. Solo difería el texto del cuaderno.
                Notebook.SetObjective("Vuelve a la cabaña y descansa hasta el amanecer.");
                saves.RequestSave("Tras la desaparición");
                yield return WaitFor(() => !saves.SavePending, 3f);
            }
            Expect(saves.Load(), "Se carga la partida guardada tras el pliegue");
            yield return Frames(5);
            Bind();
            Expect(NightSequence.Current == NightSequence.Step.Displaced && Notebook.Objective == NightSequence.RetreatObjective,
                "La partida cargada sigue en la retirada hacia la plaza");
            if (chosenSite == "atajo")
            {
                Teleport(GameObject.Find(NightSequence.RetreatPointName).transform.position, 180f);
                yield return WaitFor(() => Cinematics.Playing, 4f);
                yield return Wait(.65f);
                yield return Press(GamepadButton.South);
                yield return WaitFor(() => !Cinematics.Playing, 5f);
            }
            else
            {
                yield return Approach(bed.InteractionPoint, CameraDirector.Mode.Ter);
                yield return Press(GamepadButton.South);
            }
            yield return Frames(3);
            Expect(NightSequence.Current == NightSequence.Step.Dawn && AnchorNetwork.DawnResolved && time.Current == TimeOfDay.Phase.Dawn
                && Notebook.Objective.Contains("prueba de dónde está la casa"), "Al amanecer se aplica el arraigo y el objetivo es buscar la casa");

            InspectionPoint mark = FindObjectsByType<InspectionPoint>().First(p => p.PersistentId == "sandbox.marca_explanada");
            yield return Approach(mark.InteractionPoint, CameraDirector.Mode.Iso);
            Expect(Same(Interactor.Current, mark), $"En la explanada hay una marca investigable: {Describe(Interactor.Current)}");

            yield return WaitFor(() => !saves.SavePending, 3f);
            Expect(saves.Load(), "Se carga el guardado del amanecer");
            yield return Frames(5);
            Bind();
            yield return Frames(3);
            SectorVariant sector = GameObject.Find("Sector de Pip").GetComponent<SectorVariant>();
            SectorVariant deposit = GameObject.Find("Depósito").GetComponent<SectorVariant>();
            Expect(NightSequence.Current == NightSequence.Step.Dawn && sector.IsAffected && deposit.IsAffected == (chosenSite == "atajo") && time.Current == TimeOfDay.Phase.Dawn,
                "Tras cargar el amanecer: explanada, consecuencia del arraigo y luz del amanecer");
        }

        IEnumerator Approach(Vector3 point, CameraDirector.Mode expectedMode, float distance = 0.75f)
        {
            Teleport(new Vector3(point.x, 0f, point.z - distance), 0f);
            // Se deja empezar la transición (de zona a zona) antes de esperar a que termine.
            yield return Frames(2);
            yield return WaitFor(() => director.Target == expectedMode && director.IsCameraSafe, 2f);
            yield return Frames(3);
        }
    }
}
#endif
