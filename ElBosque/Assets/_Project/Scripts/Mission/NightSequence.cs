using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Primera noche (C02.04–C02.06) en el orden de §12.2: descanso con guardado previo, despertar,
    /// cerradura de la casa de Pip (se puede repetir hasta ver la pista), diálogo, raíces y guardado
    /// antes del combate, encuentro que espera a la cámara, desaparición breve y omitible, y amanecer
    /// con la consecuencia del arraigo. El paso se guarda en GameState y se restaura al cargar.
    /// </summary>
    public class NightSequence : MonoBehaviour
    {
        public enum Step { Evening, Night, LockSeen, Fight, Displaced, Dawn }

        public const string RetreatObjective = "Retírate por el camino hasta la plaza.";
        public const string RetreatPointName = "Retirada a la plaza";

        public const string WakeFlag = "pip_urgente";
        public const string HelpFlag = "pip_llamada_atendida";
        public const string DoorFlag = "pip_en_puerta";
        public const string RibbonFilm = "valdara.corto_caja_testigos";

        const string StepKey = "noche/paso";

        [SerializeField] PlayerInputReader input;
        [SerializeField] CameraDirector director;
        [SerializeField] CameraRigISO isoRig;
        [SerializeField] CatMotor player;
        [SerializeField] DialogueRunner runner;
        [SerializeField] SaveSystem saves;
        [SerializeField] TimeOfDay timeOfDay;

        [Header("Casa de Pip")]
        [SerializeField] InspectionPoint lockPoint;
        [SerializeField] DialogueAsset lockDialogue;
        [SerializeField] GameObject pip;
        [Tooltip("Raíces blancas que aíslan la casa durante el combate (C02.05).")]
        [SerializeField] GameObject isolatingRoots;
        [Tooltip("Cortezas de la noche: solo existen a partir del combate.")]
        [SerializeField] GameObject nightEnemies;
        [SerializeField] EncounterController encounter;
        [SerializeField] SectorVariant pipSector;
        [Tooltip("Parte visual que se pliega en la secuencia.")]
        [SerializeField] Transform houseVisual;
        [Tooltip("Volumen de la casa: el gato debe estar fuera antes de sustituirla (§12.3).")]
        [SerializeField] BoxCollider houseVolume;
        [SerializeField] Transform safePoint;
        [SerializeField] Transform houseFocus;
        [Tooltip("Dónde despierta el gato.")]
        [SerializeField] Transform wakePoint;
        [Tooltip("Punto de la puerta donde Pip espera al despertar.")]
        [SerializeField] Transform pipWakePoint;
        [SerializeField] float cinematicSeconds = 3.2f;
        [SerializeField] string dawnObjective = "Encuentra una prueba de dónde está la casa de Pip.";
        [Tooltip("En Valdara la cama permanece bloqueada aunque la elección exista mientras la fase siga siendo tarde.")]
        [SerializeField] bool requireNightBeforeRest;

        [Header("Marcas")]
        [SerializeField] string nightFlag = "noche";
        [SerializeField] string fightFlag = "noche_combate";
        [SerializeField] string displacedFlag = "pip_desplazado";
        [SerializeField] string dawnFlag = "amanecer";

        [Header("Cortos de Valdara")]
        [SerializeField] Cutscene sleepCutscene;
        [SerializeField] Cutscene foldCutscene;
        bool sleepRequested;
        bool foldRequested;

        const string FoldReactionId = "valdara.reaccion_casa_plegada";
        bool foldReactionPending;
        bool dialoguePending;
        bool dialogueRunning;
        bool cinematic;
        bool displacementApplied;
        float cinematicTime;

        public static Step Current => (Step)Mathf.RoundToInt(GameState.GetValue(StepKey, 0f));
        public bool IsPlayingCinematic => cinematic || (foldCutscene != null && foldCutscene.IsPlaying);

        void Awake()
        {
            // Antes de cualquier Start: las Cortezas deben existir si el encuentro ya empezó o terminó.
            if (nightEnemies != null) nightEnemies.SetActive(Current >= Step.Fight);
        }

        void Start()
        {
            if (requireNightBeforeRest) RestoreValdaraNight();
            Step step = Current;
            // C13.06 prevalece sobre el paso de la primera noche que conservan algunas partidas de campaña.
            bool morning = step >= Step.Dawn || (requireNightBeforeRest && GameState.Reached(HeartJourney.Restored));
            timeOfDay.Apply(morning ? TimeOfDay.Phase.Dawn : step >= Step.Night ? TimeOfDay.Phase.Night : TimeOfDay.Phase.Evening);
            if (requireNightBeforeRest && step == Step.Night && GameState.HasFlag(WakeFlag)
                && !GameState.HasFlag(DoorFlag) && pipWakePoint != null)
                pip.transform.SetPositionAndRotation(pipWakePoint.position, pipWakePoint.rotation);
            pip.SetActive(GameState.HasFlag(WakeFlag) && step < Step.Displaced);
            isolatingRoots.SetActive(step == Step.Fight);
            if (step >= Step.Displaced) pipSector.Apply(true);
            if (step == Step.Displaced) Notebook.SetObjective(RetreatObjective);
            lockPoint.FirstReadClosed.AddListener(OnLockRead);
            // En el mismo fotograma en que termina el combate, antes de que la cámara vuelva a las zonas.
            encounter.Completed += OnEncounterCompleted;
            // Cargar justo después de leer la cerradura: el diálogo aún no ha ocurrido.
            dialoguePending = step == Step.LockSeen;
        }

        void RestoreValdaraNight()
        {
            if (Current == Step.Evening && GameState.HasFlag("prueba_cinta_preservada")
                && (GameState.Reached(RibbonFilm) || AnchorNetwork.HasChoice))
                BeginNightForChoice();

            // Una elección ya confirmada acredita la entrega. Volver a la cabaña no repite el corto en esos guardados.
            if (AnchorNetwork.HasChoice && GameState.HasFlag("prueba_cinta_preservada")) GameState.TryConsume(RibbonFilm);

            // Antes del recorrido con farol se podía guardar después de abrir la cerradura.
            if (Current >= Step.LockSeen && Current < Step.Displaced)
            {
                GameState.SetFlag(WakeFlag);
                GameState.SetFlag(HelpFlag);
                GameState.SetFlag(DoorFlag);
            }
            else if (Current == Step.Night && sleepCutscene != null && sleepCutscene.HasPlayed)
                GameState.SetFlag(WakeFlag);
        }

        // ---------- descanso ----------

        // La cama no es una lista de requisitos: cada bloqueo es un motivo de Brumo con su señal en el mundo (el borde dorado de la
        // caja mientras la cinta espera; las raíces y la ranura de bronce junto al pozo mientras falta elegir). El paso exacto, en el cuaderno.
        const string PendingRibbonReason = "Brumo no apagará la lámpara sin dejar la cinta a salvo en su caja, junto al farol.";
        const string PendingChoiceReason = "Antes de dormir, elige qué lugar proteger esta noche en el soporte del pozo.";

        string BeforeRibbon()
        {
            if (!requireNightBeforeRest) return PendingRibbonReason;
            if (!GameState.Reached("brumo_conocido")) return "Primero debería pedirle a Brumo un sitio para pasar la noche.";
            if (!GameState.Reached("valdara.pip_farol")) return "Me falta colgar el farol con Pip en el porche.";
            return "Brumo me espera junto al farol. Voy a poner la cinta de Pip en su caja.";
        }

        /// <summary>Qué se puede hacer en la cama ahora. Null = se puede dormir.</summary>
        public string RestBlockedReason(string requiredFlag)
        {
            switch (Current)
            {
                case Step.Evening:
                    if (requireNightBeforeRest && !GameState.HasFlag(nightFlag)) return BeforeRibbon();
                    goto case Step.Night;
                case Step.Night:
                    if (GameState.HasFlag(WakeFlag))
                        return requireNightBeforeRest ? "Pip te espera. Acompáñalo hasta su puerta." : "Los golpes vienen de la puerta de Pip.";
                    if (!GameState.HasFlag(requiredFlag)) return BeforeRibbon();
                    if (!AnchorNetwork.HasChoice) return PendingChoiceReason;
                    return null;
                case Step.Displaced:
                    return null;
                default:
                    return "Alguien golpea una puerta: no puedes dormir ahora";
            }
        }

        public bool RestHidden => Current == Step.Dawn;

        public void Rest(string requiredFlag = "prueba_cinta_preservada")
        {
            if ((Current == Step.Evening || Current == Step.Night) && !sleepRequested && RestBlockedReason(requiredFlag) == null) BeginNight();
            else if (Current == Step.Displaced) FinishDawn();
        }

        void BeginNight()
        {
            // Guardado previo (§12.2): cargar aquí vuelve a la tarde con todo preparado.
            bool playsWake = sleepCutscene != null && !sleepCutscene.HasPlayed;
            if (playsWake && requireNightBeforeRest && wakePoint && wakePoint.parent)
            {
                var cabinDoor = wakePoint.parent.Find("Puerta");
                if (cabinDoor && cabinDoor.TryGetComponent(out Door door)) door.CloseForRest();
            }
            saves.RequestSave("Antes de la noche", playsWake && requireNightBeforeRest ? string.Empty : null);
            if (playsWake)
            {
                sleepRequested = true;
                sleepCutscene.Play();
                return;
            }
            NightFalls();
            FinishWake();
            GameAudio.PlayAt(SoundKeys.Knock, lockPoint.transform.position, 0.4f);
        }

        // Pasos del corto, incluidos en la resolución al omitir.
        public void NightFalls()
        {
            if (Current >= Step.Night) return;
            SetStep(Step.Night);
            GameState.SetFlag(nightFlag);
            timeOfDay.TransitionTo(TimeOfDay.Phase.Night);
        }

        /// <summary>
        /// Hace caer la tarde antes de la elección del arraigo. Se llama al registrar la cinta, cuando el
        /// jugador ya ha visto qué prueba queda protegida. Es idempotente para partidas antiguas en las
        /// que la cama aún conserva el evento de cambio de fase.
        /// </summary>
        public void BeginNightForChoice()
        {
            if (Current >= Step.Night || !GameState.HasFlag("prueba_cinta_preservada")) return;
            NightFalls();
        }

        public void FinishWake()
        {
            sleepRequested = false;
            if (requireNightBeforeRest && (Current != Step.Night || GameState.HasFlag(WakeFlag))) return;
            player.Teleport(wakePoint.position, wakePoint.rotation);
            if (pip != null)
            {
                if (pipWakePoint != null) pip.transform.SetPositionAndRotation(pipWakePoint.position, pipWakePoint.rotation);
                pip.SetActive(true);
            }
            GameState.SetFlag(WakeFlag);
            Notebook.SetObjective(requireNightBeforeRest
                ? "Habla con Pip en la puerta de la cabaña. Ha oído golpes y necesita ayuda."
                : "Sigue los golpes hasta la puerta de Pip.");
            if (requireNightBeforeRest && sleepCutscene && sleepCutscene.IsPlaying)
                StartCoroutine(ConfirmRestAfterFilm());
            else Messages.Show("Unos golpes te despiertan…");
        }

        System.Collections.IEnumerator ConfirmRestAfterFilm()
        {
            while (sleepCutscene && sleepCutscene.IsPlaying) yield return null;
            if (saves.LastLabel == "Antes de la noche") Messages.Show("Partida guardada antes de la noche.");
        }

        public void LightDawn() => timeOfDay.TransitionTo(TimeOfDay.Phase.Dawn);

        public void FinishDawn()
        {
            if (Current != Step.Displaced) return;
            SetStep(Step.Dawn);
            GameState.SetFlag(dawnFlag);
            AnchorNetwork.ResolveDawn();
            if (timeOfDay.Current != TimeOfDay.Phase.Dawn) LightDawn();
            Notebook.SetObjective(dawnObjective);
            string confirmation = AnchorNetwork.Chosen != null
                ? "Partida guardada. Al amanecer " + AnchorNetwork.Chosen.Benefit
                : "Amanecer guardado. Comprueba qué resistió.";
            saves.RequestSave("Amanecer", confirmation);
        }

        // ---------- cerradura, diálogo y combate ----------

        void OnLockRead()
        {
            if (Current != Step.Night || (requireNightBeforeRest && !GameState.HasFlag(DoorFlag))) return;
            SetStep(Step.LockSeen);
            dialoguePending = true;
        }

        void Update()
        {
            // Al volver de INS ya hemos oído al eco. Pip, el del porche, busca al gato
            // desde la primera réplica. También funciona al cargar en LockSeen.
            if (requireNightBeforeRest && (dialoguePending || dialogueRunning) && pip && pip.activeInHierarchy)
            {
                Vector3 toCat = Vector3.ProjectOnPlane(player.transform.position - pip.transform.position, Vector3.up);
                if (toCat.sqrMagnitude > .001f)
                    pip.transform.rotation = Quaternion.RotateTowards(pip.transform.rotation,
                        Quaternion.LookRotation(toCat), 480f * Time.deltaTime);
            }
            // El diálogo espera a que la cámara vuelva de la inspección y haya control (§11.7).
            if (dialoguePending && director.IsCameraSafe && input.IsGameplay && !runner.IsRunning)
            {
                dialoguePending = false;
                dialogueRunning = true;
                runner.Begin(lockDialogue, "Pip");
            }
            else if (dialogueRunning && !runner.IsRunning)
            {
                dialogueRunning = false;
                BeginFight();
            }

            if (Current == Step.Fight && !foldRequested && !cinematic && encounter.Current == EncounterController.State.Completed) BeginCinematic();
            if (cinematic) UpdateCinematic();
            if (foldReactionPending && director.IsCameraSafe && input.IsGameplay && !runner.IsRunning && !Cinematics.Playing)
            {
                foldReactionPending = false;
                Messages.Show("¿Pip…? ¿Elio?");
            }
        }

        void BeginFight()
        {
            SetStep(Step.Fight);
            GameState.SetFlag(fightFlag);
            isolatingRoots.SetActive(true);
            nightEnemies.SetActive(true);
            Notebook.SetObjective("Las raíces blancas aíslan la casa de Pip. Desarma las Cortezas.");
            // Punto de control de la noche (§12.4): tras la cerradura y antes del combate.
            saves.RequestSave("Antes del combate");
        }

        // ---------- desaparición ----------

        void OnEncounterCompleted()
        {
            if (Current == Step.Fight && !foldRequested && !cinematic) BeginCinematic();
        }

        void BeginCinematic()
        {
            if (foldCutscene != null && !foldCutscene.HasPlayed)
            {
                foldRequested = true;
                foldCutscene.Play();
                return;
            }
            cinematic = true;
            displacementApplied = false;
            cinematicTime = 0f;
            Cinematics.Playing = true;
            director.CinematicActive = true;
            player.Lock(this);
            input.SetContext(InputContext.Cinematic);
            isoRig.OverrideFocus(houseFocus.position);
            GameAudio.PlayAt(SoundKeys.HouseFolds, houseVisual.position, 0.5f);
        }

        void UpdateCinematic()
        {
            // Omitir aplica el resultado una sola vez y devuelve el control en el mismo punto (§12.5).
            if (input.ConfirmPressedThisFrame || input.CancelPressedThisFrame)
            {
                ApplyDisplacement();
                EndCinematic();
                return;
            }

            cinematicTime += Time.deltaTime;
            float fold = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.6f, 2.2f, cinematicTime));
            // El marco de la puerta se pliega: la casa se aplasta y se tuerce antes de desaparecer.
            houseVisual.localScale = new Vector3(1f + fold * 0.15f, 1f - fold * 0.9f, 1f - fold * 0.5f);
            houseVisual.localRotation = Quaternion.Euler(0f, fold * 25f, fold * 8f);
            if (cinematicTime >= 1.4f && pip.activeSelf) pip.SetActive(false);
            if (cinematicTime >= 2.2f) ApplyDisplacement();
            if (cinematicTime >= cinematicSeconds) EndCinematic();
        }

        public void MoveOutOfHouse()
        {
            if (houseVolume.bounds.Contains(player.transform.position + Vector3.up * 0.4f))
                player.Teleport(safePoint.position, safePoint.rotation);
        }

        public void ApplyDisplacement()
        {
            if (displacementApplied) return;
            displacementApplied = true;
            MoveOutOfHouse();
            houseVisual.localScale = Vector3.one;
            houseVisual.localRotation = Quaternion.identity;
            pip.SetActive(false);
            isolatingRoots.SetActive(false);
            pipSector.Apply(true);
            SetStep(Step.Displaced);
            GameState.SetFlag(displacedFlag);
            Notebook.NotePlace("Casa de Pip", "Anoche el marco de la puerta se plegó. Pip y Elio desaparecieron con la casa; solo queda una explanada.");
        }

        void EndCinematic()
        {
            cinematic = false;
            Cinematics.Playing = false;
            director.CinematicActive = false;
            isoRig.OverrideFocus(null);
            player.Unlock(this);
            input.SetContext(InputContext.Exploration);
            FinishDisplacement();
        }

        public void FinishDisplacement()
        {
            foldRequested = false;
            // Se consume antes de solicitar el guardado: al cargar no se vuelve a iniciar.
            foldReactionPending = GameState.TryConsume(FoldReactionId);
            Notebook.SetObjective(RetreatObjective);
            saves.RequestSave("Tras la desaparición");
        }

        static void SetStep(Step step) => GameState.SetValue(StepKey, (int)step);

#if UNITY_EDITOR || DEBUG
        /// <summary>Atajo de pruebas: resuelve la noche sin jugarla (para comprobar otras partes).</summary>
        public void DebugSkipNight()
        {
            if (sleepRequested && sleepCutscene != null) sleepCutscene.Resolve();
            if (Current < Step.Night || Current >= Step.Displaced) return;
            if (foldRequested && foldCutscene != null) { foldCutscene.Resolve(); return; }
            ApplyDisplacement();
        }
#endif
    }
}
