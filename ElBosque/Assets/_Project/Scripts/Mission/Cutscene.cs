using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UIElements;

namespace ElBosque.Mission
{
    /// <summary>
    /// Corto dentro del juego (§6 «CINE», §11.2 CameraSequence): una lista de pasos con su segundo (<see cref="CutsceneStep"/>)
    /// que mueve actores, cámara, subtítulos, sonidos e hitos con los modelos de la escena. Los pasos son datos: los pone el
    /// constructor (SandboxBuilder.Cortos.cs) y se retocan en el Inspector.
    /// <list type="bullet">
    /// <item><b>Empieza</b> al alcanzarse <see cref="playWhen"/> o al llamar a <see cref="Play"/>, cuando la cámara está quieta
    /// en isométrica y el jugador tiene el control. Queda registrado como evento consumido: no se repite al cargar.</item>
    /// <item><b>Cámara</b>: como el vuelo de bienvenida, la toma después del director (que sigue calculando su isométrica) y se
    /// la devuelve mezclada, proyección incluida: el último fotograma del corto es el primero de juego.</item>
    /// <item><b>Omitir</b> (Confirmar o Cancelar, §12.5): funde a negro, aplica lo que faltaba de cada paso —sitios finales,
    /// piezas, hitos, objetos— una sola vez y devuelve el control como si se hubiera visto entero.</item>
    /// <item><b>Pausa y guardado</b>: cuenta con el tiempo del juego (con <see cref="Time.timeScale"/> a 0 se detiene) y en
    /// contexto Cinematic, donde Esc omite, no se abre la pausa y SaveSystem espera.</item>
    /// </list>
    /// </summary>
    [DefaultExecutionOrder(1000)]
    public class Cutscene : MonoBehaviour
    {
        /// <summary>Lo que lleva hecho un paso en esta reproducción.</summary>
        sealed class Run
        {
            public bool started;
            public bool done;
            /// <summary>Lo que dura de verdad (el recorrido de un Mover se mide al empezar).</summary>
            public float seconds;

            // Mover
            public Vector3[] path;
            public float[] along;
            public float length;
            public float firstSpeed, lastSpeed;
            public float fullSeconds;
            public float travelled;
            public float lastLocal;
            public string loop;
            /// <summary>El clip del recorrido espera a que NpcAnimator vea que ya no camina (si no, lo quitaría).</summary>
            public bool loopPending;
            public float nextSound;

            // Animación con duración: el clip que hay que mantener.
            public string clip;

            // Mirar y escalar
            public Quaternion fromRotation;
            public Vector3 fromScale;

            // Plano
            public Vector3 origin, right, forward;
            public float distance;
            public float side = 1f;
            public CameraPose blendFrom;
            public float blendFromMix;
        }

        enum Phase { Idle, Playing, SkipOut, SkipIn }

        [Tooltip("Evento consumido con el que queda registrado que ya se vio.")]
        [SerializeField] string persistentId;
        [SerializeField] CameraDirector director;
        [SerializeField] CatMotor player;
        [SerializeField] PlayerInputReader input;
        [Tooltip("Opcional: no empieza con una conversación en curso.")]
        [SerializeField] DialogueRunner runner;

        [Header("Cuándo")]
        [Tooltip("Empieza solo al alcanzarse este hito; vacío = solo con Play().")]
        [SerializeField] string playWhen;
        [Tooltip("No empieza si ya se alcanzó alguno de estos hitos (partidas antiguas).")]
        [SerializeField] string[] unless = new string[0];
        [Tooltip("Opcional: solo con el gato a menos de nearDistance de aquí, y con esto a la vista en la escena (activo).")]
        [SerializeField] Transform near;
        [SerializeField] float nearDistance = 4f;
        [Tooltip("Segundos con todo en orden antes de empezar.")]
        [SerializeField] float startDelay;

        [Header("Omitir y volver")]
        [SerializeField] bool skippable = true;
        [Tooltip("Segundos del principio en que todavía no se puede omitir (la pulsación que lo provocó).")]
        [SerializeField] float noSkipSeconds = 0.4f;
        [Tooltip("Al omitir, lo que tarda en irse a negro y en volver.")]
        [SerializeField] float skipFadeOut = 0.2f;
        [SerializeField] float skipFadeIn = 0.3f;
        [Tooltip("Si ningún paso vuelve al juego, la mezcla final dura esto.")]
        [SerializeField] float returnSeconds = 1.2f;
        [Tooltip("En una habitación, une las dos cámaras interiores en línea recta para no atravesar mobiliario al orbitar el foco.")]
        [SerializeField] bool returnInsideRoom;

        [Header("Mientras dura")]
        [Tooltip("Se apagan mientras dura y vuelven después: lo que movería a los actores por su cuenta (ScriptedWalk).")]
        [SerializeField] Behaviour[] pausedBehaviours = new Behaviour[0];
        [Tooltip("Metros que se dibujan más allá del foco. 0 = el plano lejano de la isométrica.")]
        [SerializeField] float farClip = 140f;
        [Tooltip("Metros más allá del foco a los que deja de dibujarse la capa «Decorado». 0 = todo.")]
        [SerializeField] float decorDistance = 45f;
        [Tooltip("Cielo panorámico (como el del vuelo de bienvenida); vacío = el fondo de la cámara.")]
        [SerializeField] Material skyMaterial;
        [Tooltip("Segundos en que entran y salen las barras negras.")]
        [SerializeField] float barSeconds = 0.45f;
        [Header("Fundido narrativo")]
        [Tooltip("Inicio del fundido a negro dentro del corto. Menor que 0 = desactivado.")]
        [SerializeField] float blackoutStart = -1f;
        [Tooltip("Final del fundido a negro dentro del corto. Durante este tramo la pantalla permanece negra.")]
        [SerializeField] float blackoutEnd = -1f;
        [SerializeField] Font nameFont;
        [SerializeField] Font textFont;

        [Header("Pasos")]
        [SerializeField] List<CutsceneStep> steps = new List<CutsceneStep>();
        [Tooltip("Al acabar, se haya visto entero u omitido.")]
        [SerializeField] UnityEvent finished = new UnityEvent();

        const string DecorLayer = "Decorado";
        /// <summary>
        /// Un tirón de carga no se salta medio corto. Por debajo de 10 fps el corto va más lento que las animaciones (que van
        /// con el reloj del juego); a 0,05 ya se notaba con las capturas de las pruebas, que paran cada una 0,1–0,3 s.
        /// </summary>
        const float MaxStep = 0.1f;
        const float CameraProbe = 0.12f;

        Phase phase;
        bool pending;
        float waited;
        float time;
        float fadeTime;
        float bars;
        Run[] runs;
        int[] order;
        int shot = -1;
        int lineShown = -1;
        // Conversación en curso (paso Diálogo): el corto espera y la cámara va con quien habla.
        int talk = -1;
        bool talkerSpeaking, talkOpening, wasBoth;
        int talkLines;
        DialogueLine talkLine;
        float talkSince;
        CameraPose talkFrom;
        float talkFromMix;
        TalkShots.Axes talkAxes;
        Transform puestoDeConversacion;
        bool returning;
        float returnTime;
        float returnTotal;
        CameraPose returnFrom;
        float returnFromMix;
        bool leave;
        bool[] wasEnabled;
        readonly HashSet<Transform> actors = new HashSet<Transform>();
        static readonly RaycastHit[] probeHits = new RaycastHit[12];

        Camera cam;
        // Plano lejano del juego al empezar (el de la isométrica, o el de TER si empezó en una zona TER).
        float isoFar;
        // Si empezó en isométrica: el director se queda en ella mientras dura (CinematicActive). En TER no se le marca, porque
        // su transición a la isométrica cambiaría el contexto de entrada; se sigue su cámara TER.
        bool holdsDirector;
        // Conversación puesta en escena (Stage): ni se guarda, ni toca el contexto de entrada (es del diálogo), ni bloquea al
        // gato; al acabar la conversación, la vuelta es ya con el jugador al mando (C08.03).
        bool staged;
        CameraPose liveGame;
        bool withBars = true;
        static int playing;
        float[] savedLayerDistances;
        readonly float[] layerDistances = new float[32];
        Vector3 gameCamera;
        CameraPose placed;
        float placedMix;
        CutsceneOverlay overlay;
        Material skyInstance;
        Texture2D skyTexture;
        Material savedSkybox;
        CameraClearFlags savedClearFlags;
        bool skyOn;

        public string PersistentId => persistentId;
        /// <summary>Si hay algún corto en marcha, también una conversación puesta en escena.</summary>
        public static bool AnyPlaying => playing > 0;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetPlaying() => playing = 0;
        public string PlayWhen => playWhen;
        public bool HasPlayed => GameState.IsConsumed(persistentId);
        public bool IsPlaying => phase != Phase.Idle;
        /// <summary>Segundo del corto (las pruebas sincronizan con él sus capturas).</summary>
        public bool ShowingSteps => phase == Phase.Playing;
        public float CurrentTime => IsPlaying ? time : 0f;
        /// <summary>Los pasos, para el constructor.</summary>
        public List<CutsceneStep> Steps => steps;
        /// <summary>Al acabar, se haya visto entero u omitido (el constructor le añade lo que tenga que pasar después).</summary>
        public UnityEvent Finished => finished;

        // ---------- Empezar ----------

        /// <summary>
        /// Pone en escena una conversación que acaba de empezar (DialogueStaging): encuadre de los dos, quien habla de cerca,
        /// el personaje se gira hacia el gato, bandas si se quieren y vuelta suave a la cámara del juego. Los pasos se hacen
        /// aquí; este corto es solo el escenario (sin hito ni pasos propios en la escena). Devuelve si ha empezado.
        /// </summary>
        public bool Stage(Transform partner, DialogueStage.Settings settings)
        {
            if (phase != Phase.Idle || partner == null || runner == null || !runner.IsRunning) return false;
            if (!director.IsCameraSafe || director.Target == CameraDirector.Mode.Ins || director.CombatActive || director.CinematicActive
                || Cinematics.Playing || AnyPlaying) return false;
            steps.Clear();
            if (settings.turnToCat)
                steps.Add(new CutsceneStep { kind = CutsceneStepKind.Turn, note = "Se gira hacia el gato", target = partner, target2 = player.transform, seconds = 0.35f });
            steps.Add(new CutsceneStep { kind = CutsceneStepKind.Dialogue, note = "La conversación en curso", target2 = partner, twoShotFirst = settings.twoShotFirst });
            steps.Add(new CutsceneStep { kind = CutsceneStepKind.ReturnToGame, start = 0.01f, note = "Vuelta al juego", seconds = Mathf.Max(0.2f, settings.returnSeconds) });
            staged = true;
            withBars = settings.bars;
            Begin();
            if (phase != Phase.Idle) return true;
            staged = false;
            withBars = true;
            steps.Clear();
            return false;
        }

        /// <summary>Corto de una interacción que aporta sus planos y subtítulos al activarse.</summary>
        internal static Cutscene CreateManual(GameObject owner, string id, CatMotor cat)
        {
            var film = owner.AddComponent<Cutscene>();
            film.persistentId = id;
            film.player = cat;
            film.input = cat.GetComponent<PlayerInputReader>();
            film.director = Camera.main.GetComponent<CameraDirector>();
            film.runner = FindAnyObjectByType<DialogueRunner>();
            var fonts = PauseMenuAssets.Load();
            if (fonts) { film.nameFont = fonts.titleFont; film.textFont = fonts.textFont; }
            return film;
        }

        /// <summary>Lo pide (un evento de escena): empieza en cuanto se pueda, si no se ha visto.</summary>
        public void Play()
        {
            if (!HasPlayed) pending = true;
        }

        void WatchForStart()
        {
            if (HasPlayed || (!pending && (string.IsNullOrEmpty(playWhen) || !GameState.Reached(playWhen)))) return;
            if (AnyReached(unless)) return;
            bool far = near != null && (!near.gameObject.activeInHierarchy
                || Vector3.ProjectOnPlane(near.position - player.transform.position, Vector3.up).magnitude > nearDistance);
            if (far || !CanStart())
            {
                waited = 0f;
                return;
            }
            waited += Time.deltaTime;
            if (waited >= startDelay) Begin();
        }

        /// <summary>
        /// Control del jugador y cámara quieta (§11.7), en isométrica o en una zona TER (sin marcar la cinemática al director:
        /// ver <see cref="holdsDirector"/>). No durante una inspección.
        /// </summary>
        bool CanStart() => !AnyPlaying && input.IsGameplay && director.IsCameraSafe && director.Target != CameraDirector.Mode.Ins
            && !director.CombatActive && !director.CinematicActive && !Cinematics.Playing
            && (runner == null || !runner.IsRunning) && !player.IsBusy && !player.IsLocked;

        static bool AnyReached(string[] keys)
        {
            foreach (string key in keys)
                if (!string.IsNullOrEmpty(key) && GameState.Reached(key)) return true;
            return false;
        }

        void Begin()
        {
            if (!staged && !GameState.TryConsume(persistentId)) return;
            pending = false;
            Prepare();
            phase = Phase.Playing;
            time = 0f;
            bars = 0f;
            returning = false;
            leave = false;
            cam = Camera.main;
            // El director acaba de poner la cámara del juego: su plano lejano y sus distancias por capa son los del juego.
            isoFar = cam.farClipPlane;
            savedLayerDistances = cam.layerCullDistances;
            holdsDirector = !staged && director.Target == CameraDirector.Mode.Iso;
            liveGame = CameraFromGame();
            placed = GamePose(out placedMix);
            gameCamera = placed.Position;
            playing++;

            if (!staged)
            {
                Cinematics.Playing = true;
                Cinematics.SkipUnavailable = !skippable;
                player.Lock(this);
                input.SetContext(InputContext.Cinematic);
            }
            if (holdsDirector) director.CinematicActive = true;
            PauseBehaviours();
            VisualElement hud = FindAnyObjectByType<HudView>().GetComponent<UIDocument>().rootVisualElement;
            overlay = CutsceneOverlay.For(hud, nameFont, textFont);
            overlay.Show();
            SkyOn();
            Advance();
        }

        /// <summary>Deja los pasos listos para una reproducción, en orden de segundo (a igualdad, el de la lista).</summary>
        void Prepare()
        {
            runs = new Run[steps.Count];
            order = new int[steps.Count];
            for (int i = 0; i < steps.Count; i++)
            {
                runs[i] = new Run();
                order[i] = i;
            }
            System.Array.Sort(order, (a, b) => steps[a].start != steps[b].start ? steps[a].start.CompareTo(steps[b].start) : a.CompareTo(b));
            actors.Clear();
            shot = -1;
            lineShown = -1;
            talk = -1;
        }

        // ---------- Ciclo ----------

        void Update()
        {
            if (phase == Phase.Idle)
            {
                WatchForStart();
                return;
            }
            float dt = Mathf.Min(Time.deltaTime, MaxStep);
            if (dt <= 0f) return;

            bars = Mathf.MoveTowards(bars, returning || phase == Phase.SkipIn || !withBars ? 0f : 1f, dt / Mathf.Max(barSeconds, 0.01f));
            overlay.Bars = Mathf.SmoothStep(0f, 1f, bars);
            overlay.Tick(dt);
            if (phase == Phase.Playing) overlay.Shade = NarrativeShade(time);

            switch (phase)
            {
                case Phase.Playing:
                    if (skippable && !staged && !returning && talk < 0 && time > noSkipSeconds && (input.ConfirmPressedThisFrame || input.CancelPressedThisFrame))
                    {
                        phase = Phase.SkipOut;
                        fadeTime = 0f;
                        Cinematics.SkipUnavailable = true;
                    }
                    Proceed(dt);
                    return;

                case Phase.SkipOut:
                    // Sigue viéndose mientras se oscurece: lo que falta se aplica con la pantalla en negro.
                    fadeTime += dt;
                    overlay.Shade = fadeTime / Mathf.Max(skipFadeOut, 0.01f);
                    if (fadeTime < skipFadeOut)
                    {
                        Proceed(dt);
                        return;
                    }
                    ApplyRemaining();
                    overlay.HideLine();
                    bars = 0f;
                    overlay.Bars = 0f;
                    phase = Phase.SkipIn;
                    fadeTime = 0f;
                    return;

                case Phase.SkipIn:
                    fadeTime += dt;
                    overlay.Shade = 1f - fadeTime / Mathf.Max(skipFadeIn, 0.01f);
                    if (fadeTime >= skipFadeIn) leave = true;
                    return;
            }
        }

        float NarrativeShade(float at)
        {
            if (blackoutStart < 0f || blackoutEnd <= blackoutStart || at < blackoutStart || at > blackoutEnd) return 0f;
            const float edge = .42f;
            if (at < blackoutStart + edge) return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(blackoutStart, blackoutStart + edge, at));
            if (at > blackoutEnd - edge) return Mathf.SmoothStep(1f, 0f, Mathf.InverseLerp(blackoutEnd - edge, blackoutEnd, at));
            return 1f;
        }

        void Proceed(float dt)
        {
            if (talk >= 0)
            {
                if (runner != null && runner.IsRunning) return;
                EndTalk();
            }
            time += dt;
            if (returning) returnTime += dt;
            Advance();
            bool allDone = AllDone();
            if (!returning && allDone) StartReturn(returnSeconds);
            if (returning && returnTime >= returnTotal && allDone) leave = true;
        }

        void LateUpdate()
        {
            if (phase == Phase.Idle) return;
            // El director ya ha puesto este fotograma su cámara (va antes): en TER es la pose a la que se vuelve.
            if (director.Target != CameraDirector.Mode.Iso) liveGame = CameraFromGame();
            UpdateCamera();
            if (leave) Finish();
        }

        void Advance()
        {
            foreach (int i in order)
            {
                Run run = runs[i];
                CutsceneStep step = steps[i];
                if (run.done || time < step.start) continue;
                if (!run.started) BeginStep(i);
                if (run.done) continue;
                float local = time - step.start;
                bool over = local >= run.seconds;
                Tick(step, run, over ? run.seconds : local);
                if (!over) continue;
                EndStep(i);
                run.done = true;
            }
        }

        bool AllDone()
        {
            foreach (Run run in runs)
                if (!run.done) return false;
            return true;
        }

        // ---------- Pasos ----------

        static bool NeedsTarget(CutsceneStepKind kind) => kind == CutsceneStepKind.Move || kind == CutsceneStepKind.Turn
            || kind == CutsceneStepKind.Animate || kind == CutsceneStepKind.Piece || kind == CutsceneStepKind.Scale;

        /// <summary>Los pasos que tocan la animación del objetivo: al acabar el corto se le devuelve la suya.</summary>
        static bool IsActing(CutsceneStep step) => step.target != null
            && (step.kind == CutsceneStepKind.Move || step.kind == CutsceneStepKind.Animate || step.kind == CutsceneStepKind.Line);

        /// <summary>Si el paso no se hace: su hito ya se alcanzó, o le falta el actor (borrado de la escena).</summary>
        bool Omitted(CutsceneStep step)
        {
            if (!string.IsNullOrEmpty(step.skipIfReached) && AnyReached(step.skipIfReached.Split('|'))) return true;
            if (step.target != null || !NeedsTarget(step.kind)) return false;
            Debug.LogWarning($"[El Bosque] El corto «{name}» tiene un paso sin objetivo: {step.kind} {step.note}", this);
            return true;
        }

        void BeginStep(int i)
        {
            CutsceneStep step = steps[i];
            Run run = runs[i];
            run.started = true;
            run.seconds = step.seconds;
            if (Omitted(step))
            {
                run.done = true;
                return;
            }
            if (IsActing(step)) actors.Add(step.target);
            switch (step.kind)
            {
                case CutsceneStepKind.Shot:
                    SetAxes(step, run);
                    run.blendFrom = placed;
                    run.blendFromMix = placedMix;
                    run.seconds = Mathf.Max(step.moves ? step.seconds : 0f, step.blend);
                    shot = i;
                    break;
                case CutsceneStepKind.ReturnToGame:
                    StartReturn(step.seconds);
                    break;
                case CutsceneStepKind.Move:
                    MeasurePath(step, run);
                    BeginMoveAnimation(step, run);
                    break;
                case CutsceneStepKind.Turn:
                    run.fromRotation = step.target.rotation;
                    if (run.seconds <= 0f && step.turnSpeed > 0f)
                        run.seconds = Quaternion.Angle(run.fromRotation, TurnGoal(step)) / step.turnSpeed;
                    break;
                case CutsceneStepKind.Animate:
                    run.clip = CutsceneActors.Available(step.target, step.clip);
                    CutsceneActors.Play(step.target, step.clip, step.fade);
                    break;
                case CutsceneStepKind.Scale:
                    run.fromScale = step.target.localScale;
                    break;
                case CutsceneStepKind.Line:
                    ReadLine(step, out string speaker, out string text);
                    if (persistentId == "valdara.corto.ventana_refugio" && speaker == "Elio") speaker = "Voz de Elio";
                    overlay.ShowLine(speaker, text);
                    lineShown = i;
                    CutsceneActors.SetTalking(step.target, true);
                    break;
                case CutsceneStepKind.Dialogue:
                    BeginTalk(i);
                    break;
                case CutsceneStepKind.Sound:
                    if (step.target != null) GameAudio.PlayAt(step.sound, step.target.position, 0f, step.volume);
                    else if (step.points.Length > 0) GameAudio.PlayAt(step.sound, step.points[0], 0f, step.volume);
                    else GameAudio.Play(step.sound);
                    break;
                default:
                    ApplyInstant(i);
                    break;
            }
        }

        void Tick(CutsceneStep step, Run run, float local)
        {
            switch (step.kind)
            {
                case CutsceneStepKind.Move:
                    TickMove(step, run, local);
                    break;
                case CutsceneStepKind.Turn:
                    float turned = run.seconds > 0f ? step.curve.Evaluate(Mathf.Clamp01(local / run.seconds)) : 1f;
                    step.target.rotation = Quaternion.Slerp(run.fromRotation, TurnGoal(step), turned);
                    break;
                case CutsceneStepKind.Scale:
                    float scaled = run.seconds > 0f ? step.curve.Evaluate(Mathf.Clamp01(local / run.seconds)) : 1f;
                    step.target.localScale = Vector3.LerpUnclamped(run.fromScale, Vector3.one * step.scale, scaled);
                    break;
                case CutsceneStepKind.Animate:
                    // Mientras dura, se mantiene: NpcAnimator quita lo puesto a mano cuando cambia lo que toca (al dejar de
                    // hablar, al pararse), y Recoger tiene que seguir hasta coger la flor.
                    if (run.seconds > 0f && run.clip != null && CutsceneActors.CurrentClip(step.target) != run.clip)
                        CutsceneActors.Play(step.target, run.clip, step.fade);
                    // Sin NpcAnimator (el gato), un estado sí/no del Animator se mantiene mientras dura.
                    else if (run.seconds > 0f && run.clip == null) CutsceneActors.HoldParameter(step.target, step.clip, true);
                    break;
            }
        }

        /// <summary>El paso acaba por su tiempo.</summary>
        void EndStep(int i)
        {
            CutsceneStep step = steps[i];
            Run run = runs[i];
            switch (step.kind)
            {
                case CutsceneStepKind.Move:
                case CutsceneStepKind.Turn:
                case CutsceneStepKind.Scale:
                    Settle(step, run);
                    break;
                case CutsceneStepKind.Animate:
                    if (step.seconds > 0f)
                    {
                        CutsceneActors.Stop(step.target);
                        CutsceneActors.HoldParameter(step.target, step.clip, false);
                    }
                    break;
                case CutsceneStepKind.Line:
                    CutsceneActors.SetTalking(step.target, false);
                    if (lineShown == i) overlay.HideLine();
                    break;
            }
        }

        /// <summary>Cómo queda el objetivo al final de un Mover, un Mirar o un Escalar (también al omitir).</summary>
        void Settle(CutsceneStep step, Run run)
        {
            switch (step.kind)
            {
                case CutsceneStepKind.Move:
                    Vector3 end = PointAt(run, DistanceAt(run, run.seconds), out Vector3 direction);
                    Quaternion rotation = step.target.rotation;
                    if (step.setYaw) rotation = Quaternion.Euler(0f, step.yaw, 0f);
                    else if (step.faceMovement && Flat(direction).sqrMagnitude > 1e-6f) rotation = Quaternion.LookRotation(Flat(direction), Vector3.up);
                    Place(step.target, end, rotation, teleport: true);
                    CutsceneActors.SetMoving(step.target, false);
                    if (run.loopPending) CutsceneActors.Play(step.target, run.loop, step.fade);
                    run.loopPending = false;
                    if (!string.IsNullOrEmpty(step.part)) CutsceneActors.KeepHeldVisible(step.target, false);
                    // Un bucle puesto para el recorrido se quita; uno de una vez (Tropezar) acaba solo.
                    if (run.loop != null && CutsceneActors.IsLooping(step.target, run.loop)) CutsceneActors.Stop(step.target);
                    break;
                case CutsceneStepKind.Turn:
                    step.target.rotation = TurnGoal(step);
                    break;
                case CutsceneStepKind.Scale:
                    step.target.localScale = Vector3.one * step.scale;
                    break;
            }
        }

        /// <summary>Los pasos que son un resultado en sí: piezas, hitos, objetos y eventos.</summary>
        void ApplyInstant(int i)
        {
            CutsceneStep step = steps[i];
            switch (step.kind)
            {
                case CutsceneStepKind.Piece:
                    ApplyPiece(step);
                    break;
                case CutsceneStepKind.Milestone:
                    if (string.IsNullOrEmpty(step.flag)) break;
                    if (step.consume) GameState.TryConsume(step.flag);
                    else GameState.SetFlag(step.flag);
                    break;
                case CutsceneStepKind.GiveItem:
                    // El evento consumido garantiza una sola entrega.
                    if (step.item != null && GameState.TryConsume($"{persistentId}/objeto/{i}")) Inventory.Add(step.item, Mathf.Max(1, step.amount));
                    break;
                case CutsceneStepKind.Event:
                    step.action.Invoke();
                    break;
                case CutsceneStepKind.Objective:
                    if (!string.IsNullOrEmpty(step.text)) Notebook.SetObjective(step.text);
                    break;
            }
        }

        // ---------- Conversación ----------

        /// <summary>
        /// Empieza la conversación del paso con el DialogueRunner (avanza con A; NpcAnimator anima a quien habla y sus gestos).
        /// Mientras dura, el corto no avanza y la cámara va por encima del hombro de quien escucha.
        /// </summary>
        void BeginTalk(int i)
        {
            CutsceneStep step = steps[i];
            Run run = runs[i];
            run.seconds = float.MaxValue;
            // Sin diálogo propio se pone en escena el que ya está en marcha (Stage).
            bool attach = step.dialogue == null;
            if (runner == null || (attach ? !runner.IsRunning : runner.IsRunning))
            {
                run.done = true;
                return;
            }
            // La charla tiene su propia caja; el reloj del corto queda detenido mientras se lee.
            overlay.HideLine(immediately: true);
            lineShown = -1;
            talk = i;
            talkSince = 0f;
            talkFrom = placed;
            talkFromMix = placedMix;
            talkerSpeaking = true;
            talkOpening = true;
            talkLines = 0;
            talkLine = null;
            wasBoth = step.twoShotFirst;
            puestoDeConversacion = null;
            if (step.target2 != null)
            {
                talkAxes = TalkShots.Make(player.transform, step.target2, gameCamera);
                if (staged && step.target2.TryGetComponent<DialogueStage>(out var escenario))
                    puestoDeConversacion = escenario.PuestoDeCamara(talkAxes);
            }
            if (!staged) Cinematics.SkipUnavailable = true;
            if (!attach) runner.Begin(step.dialogue, step.speaker);
        }

        void EndTalk()
        {
            runs[talk].done = true;
            talk = -1;
            if (!staged) Cinematics.SkipUnavailable = !skippable;
            // El plano siguiente se mezcla desde donde quedó la cámara de la conversación.
            if (shot >= 0)
            {
                runs[shot].blendFrom = placed;
                runs[shot].blendFromMix = placedMix;
            }
        }

        // Desde el plano de antes se llega mezclando; entre quien habla y quien contesta, corte.
        const float TalkBlend = 0.6f, TalkPush = 5f;

        CameraPose TalkPose(out float mix)
        {
            CutsceneStep step = steps[talk];
            mix = 0f;
            if (step.target2 == null) return placed;
            bool other = runner.Speaker != "Tú";
            // Con «twoShotFirst», la primera línea es de los dos; desde la segunda, quien habla.
            if (runner.CurrentLine != talkLine)
            {
                if (talkLine != null) talkLines++;
                talkLine = runner.CurrentLine;
            }
            if (!runner.ShowingChoices && talkLine != null && talkLine.aimGesture
                && talkLine.detailCameraOffset.sqrMagnitude > .01f
                && (string.IsNullOrEmpty(talkLine.hideDetailAfter) || !GameState.Reached(talkLine.hideDetailAfter)))
            {
                Vector3 offset = talkLine.detailCameraOffset;
                return CameraPose.Perspective(talkLine.gestureTarget, Quaternion.LookRotation(-offset), offset.magnitude, 48f);
            }
            bool both = step.twoShotFirst && talkLines == 0;
            // Cada cambio de plano es un corte, salvo el primero, que se mezcla desde el plano de antes (o el del juego).
            bool changed = both != wasBoth || (!both && other != talkerSpeaking);
            if (changed && talkSince > 0f)
            {
                talkSince = 0f;
                talkOpening = false;
            }
            talkerSpeaking = other;
            wasBoth = both;
            talkSince += Time.deltaTime;
            CameraPose pose;
            if (puestoDeConversacion != null)
            {
                Vector3 gato = talkAxes.catAt + Vector3.up * (.5f * talkAxes.catHeight);
                Vector3 vecino = talkAxes.otherAt + Vector3.up * (.5f * talkAxes.otherHeight);
                float peso = both || runner.ShowingChoices ? .5f : (other ? .68f : .32f);
                Vector3 centro = Vector3.Lerp(gato, vecino, peso);
                Vector3 vista = centro - puestoDeConversacion.position;
                pose = CameraPose.Perspective(centro, Quaternion.LookRotation(vista), vista.magnitude, both ? 39f : 35f);
            }
            else
                pose = both ? TalkShots.TwoShot(talkAxes) : TalkShots.Pose(talkAxes, other, Mathf.SmoothStep(0f, 1f, talkSince / TalkPush));
            if (!talkOpening || talkSince >= TalkBlend) return pose;
            return director.Blend(talkFrom, talkFromMix, pose, 0f, Mathf.SmoothStep(0f, 1f, talkSince / TalkBlend), out mix);
        }

        /// <summary>
        /// Lo que deja una conversación omitida sin verla: las marcas y los objetos de sus nodos, siguiendo «next» desde el
        /// primero (las preguntas no se eligen). Los objetos, una sola vez, como DialogueRunner.
        /// </summary>
        static void ApplyDialogueResults(DialogueAsset dialogue)
        {
            if (dialogue == null || dialogue.Nodes.Count == 0) return;
            var seen = new HashSet<DialogueNode>();
            for (DialogueNode node = dialogue.Nodes[0]; node != null && seen.Add(node); node = string.IsNullOrEmpty(node.next) ? null : dialogue.Find(node.next))
            {
                if (!string.IsNullOrEmpty(node.setFlag)) GameState.SetFlag(node.setFlag);
                if (node.giveItem != null && GameState.TryConsume($"dialogo/{dialogue.name}/{node.id}/objeto"))
                    Inventory.Add(node.giveItem, Mathf.Max(1, node.giveAmount));
            }
        }

        static void ApplyPiece(CutsceneStep step)
        {
            bool part = !string.IsNullOrEmpty(step.part);
            switch (step.pieceAction)
            {
                case CutscenePieceAction.Show:
                case CutscenePieceAction.Hide:
                    bool visible = step.pieceAction == CutscenePieceAction.Show;
                    if (part) CutsceneActors.ShowPart(step.target, step.part, visible);
                    else step.target.gameObject.SetActive(visible);
                    break;
                case CutscenePieceAction.Drop:
                    if (part) CutsceneActors.DropPart(step.target, step.part);
                    else step.target.SetParent(step.target2, true);
                    break;
                case CutscenePieceAction.PickUp:
                    if (part) CutsceneActors.PickUpPart(step.target, step.part);
                    else if (step.target2 != null) step.target.SetParent(step.target2, true);
                    else step.target.gameObject.SetActive(false);
                    break;
            }
        }

        static void ReadLine(CutsceneStep step, out string speaker, out string text)
        {
            speaker = step.speaker;
            text = step.text;
            if (step.dialogue == null || step.dialogue.Nodes.Count == 0) return;
            List<DialogueLine> lines = step.dialogue.Nodes[0].lines;
            if (step.dialogueLine < 0 || step.dialogueLine >= lines.Count) return;
            DialogueLine line = lines[step.dialogueLine];
            text = line.text;
            if (!string.IsNullOrEmpty(line.speaker)) speaker = line.speaker;
        }

        static Quaternion TurnGoal(CutsceneStep step)
        {
            if (step.setYaw) return Quaternion.Euler(0f, step.yaw, 0f);
            Vector3 point = step.target2 != null ? step.target2.position : step.lookAt;
            Vector3 flat = Flat(point - step.target.position);
            return flat.sqrMagnitude > 1e-6f ? Quaternion.LookRotation(flat, Vector3.up) : step.target.rotation;
        }

        // ---------- Mover ----------

        static void MeasurePath(CutsceneStep step, Run run)
        {
            int first = step.target2 != null || step.fromCurrent || step.points.Length == 0 ? 1 : 0;
            run.path = new Vector3[step.points.Length + first];
            if (first == 1) run.path[0] = (step.target2 != null ? step.target2 : step.target).position;
            step.points.CopyTo(run.path, first);
            run.along = new float[run.path.Length];
            for (int k = 1; k < run.path.Length; k++) run.along[k] = run.along[k - 1] + Vector3.Distance(run.path[k - 1], run.path[k]);
            run.length = run.along[run.along.Length - 1];
            // Sin velocidad, la pone la duración.
            float speed = step.speed > 0f ? step.speed : step.seconds > 0f ? run.length / step.seconds : 1f;
            run.firstSpeed = speed;
            run.lastSpeed = step.endSpeed >= 0f && step.speed > 0f ? step.endSpeed : speed;
            run.fullSeconds = run.length > 1e-3f ? 2f * run.length / Mathf.Max(run.firstSpeed + run.lastSpeed, 1e-3f) : 0f;
            // Un salto en el sitio dura lo que se pida; un recorrido, hasta el final o hasta el tope.
            run.seconds = run.length <= 1e-3f ? step.seconds : step.seconds > 0f ? Mathf.Min(step.seconds, run.fullSeconds) : run.fullSeconds;
        }

        static float DistanceAt(Run run, float local)
        {
            if (run.fullSeconds <= 0f) return 0f;
            float t = Mathf.Clamp(local, 0f, run.fullSeconds);
            return Mathf.Clamp(run.firstSpeed * t + (run.lastSpeed - run.firstSpeed) * t * t / (2f * run.fullSeconds), 0f, run.length);
        }

        static Vector3 PointAt(Run run, float distance, out Vector3 direction)
        {
            direction = Vector3.zero;
            if (run.path.Length == 1) return run.path[0];
            int k = 1;
            while (k < run.path.Length - 1 && distance > run.along[k]) k++;
            direction = run.path[k] - run.path[k - 1];
            float span = run.along[k] - run.along[k - 1];
            return span > 1e-5f ? Vector3.Lerp(run.path[k - 1], run.path[k], (distance - run.along[k - 1]) / span) : run.path[k];
        }

        void TickMove(CutsceneStep step, Run run, float local)
        {
            float distance = DistanceAt(run, local);
            Vector3 position = PointAt(run, distance, out Vector3 direction);
            float u = run.length > 1e-3f ? distance / run.length : run.seconds > 0f ? Mathf.Clamp01(local / run.seconds) : 1f;
            position.y += step.arc * 4f * u * (1f - u);

            Quaternion rotation = step.target.rotation;
            Vector3 flat = Flat(direction);
            if (step.faceMovement && flat.sqrMagnitude > 1e-6f)
            {
                Quaternion goal = Quaternion.LookRotation(flat, Vector3.up);
                rotation = step.turnSpeed > 0f ? Quaternion.RotateTowards(rotation, goal, step.turnSpeed * (local - run.lastLocal)) : goal;
            }
            Place(step.target, position, rotation, teleport: local <= 0f);

            if (step.roll != null && step.rollRadius > 0f)
                step.roll.Rotate(step.target.right, (distance - run.travelled) / (step.rollRadius * step.target.lossyScale.x) * Mathf.Rad2Deg, Space.World);
            // El gato no anda por su motor mientras el corto lo lleva: su Animator recibe la velocidad del recorrido.
            if (player != null && step.target == player.transform && local > run.lastLocal)
                CutsceneActors.SetPace(step.target, (distance - run.travelled) / (local - run.lastLocal));
            run.travelled = distance;
            run.lastLocal = local;

            if (run.loopPending && !CutsceneActors.IsMoving(step.target))
            {
                CutsceneActors.Play(step.target, run.loop, step.fade);
                run.loopPending = false;
            }
            if (step.soundInterval > 0f && !string.IsNullOrEmpty(step.sound) && local >= run.nextSound)
            {
                GameAudio.PlayAt(step.sound, position, 0f, step.volume);
                run.nextSound = local + step.soundInterval;
            }
        }

        /// <summary>
        /// Cómo se anima quien se mueve. Con un clip que tenga (CorrerCarrete, Tropezar) se pone ese y NpcAnimator queda
        /// «parado»: si no, al cambiar lo que toca quitaría el clip. Un salto (arco) tampoco es caminar: se deja lo que haya
        /// (así un gesto puesto antes, Recoger u Oreja, sigue). Si no, Caminar o Llevar, o lo que NpcAnimator elija por la
        /// velocidad.
        /// </summary>
        static void BeginMoveAnimation(CutsceneStep step, Run run)
        {
            if (!string.IsNullOrEmpty(step.part)) CutsceneActors.KeepHeldVisible(step.target, true);
            run.loop = CutsceneActors.Available(step.target, step.clip);
            if (run.loop != null)
            {
                CutsceneActors.SetMoving(step.target, false);
                // Si todavía lo ve caminando (venía de otro recorrido), lo pone en cuanto lo vea parado.
                run.loopPending = CutsceneActors.IsMoving(step.target);
                if (!run.loopPending) CutsceneActors.Play(step.target, run.loop, step.fade);
            }
            else if (step.arc <= 0f) CutsceneActors.SetMoving(step.target, run.length > 0.02f && run.seconds > 0.05f);
        }

        /// <summary>El gato respeta sus colisiones; los demás actores se colocan sin más.</summary>
        void Place(Transform target, Vector3 position, Quaternion rotation, bool teleport)
        {
            if (player != null && target == player.transform)
            {
                if (teleport) player.Teleport(position, rotation);
                else
                {
                    player.MoveBy(position - target.position);
                    target.rotation = rotation;
                }
                return;
            }
            target.SetPositionAndRotation(position, rotation);
        }

        static Vector3 Flat(Vector3 v) => Vector3.ProjectOnPlane(v, Vector3.up);

        // ---------- Omitir, resolver y acabar ----------

        /// <summary>
        /// Aplica lo que falta de cada paso, en orden y una sola vez (§12.5): sitios y tamaños finales, piezas, hitos, objetos
        /// y eventos. Lo que solo se ve u oye (planos, subtítulos, sonidos, animaciones) ya no hace falta.
        /// </summary>
        /// <param name="movePlayer">El gato también queda en su sitio y su rumbo del final.</param>
        void ApplyRemaining(bool movePlayer = true)
        {
            foreach (int i in order)
            {
                Run run = runs[i];
                if (run.done) continue;
                CutsceneStep step = steps[i];
                bool started = run.started;
                run.started = true;
                run.done = true;
                if (!started && Omitted(step)) continue;
                if (!movePlayer && step.target == player.transform && (step.kind == CutsceneStepKind.Move || step.kind == CutsceneStepKind.Turn)) continue;
                if (IsActing(step)) actors.Add(step.target);
                switch (step.kind)
                {
                    case CutsceneStepKind.Move:
                        if (!started) MeasurePath(step, run);
                        Settle(step, run);
                        break;
                    case CutsceneStepKind.Turn:
                    case CutsceneStepKind.Scale:
                        Settle(step, run);
                        break;
                    case CutsceneStepKind.Piece:
                    case CutsceneStepKind.Milestone:
                    case CutsceneStepKind.GiveItem:
                    case CutsceneStepKind.Event:
                    case CutsceneStepKind.Objective:
                        if (!started) ApplyInstant(i);
                        break;
                    case CutsceneStepKind.Dialogue:
                        if (!started) ApplyDialogueResults(step.dialogue);
                        break;
                }
            }
        }

        /// <summary>
        /// Da el corto por visto con su resultado, sin reproducirlo (autopruebas): lo mismo que omitirlo en el segundo cero,
        /// pero el gato se queda donde esté.
        /// </summary>
        public void Resolve()
        {
            if (phase != Phase.Idle)
            {
                ApplyRemaining();
                Finish();
                return;
            }
            if (!GameState.TryConsume(persistentId)) return;
            pending = false;
            Prepare();
            PauseBehaviours();
            ApplyRemaining(movePlayer: false);
            ReleaseActors();
            ResumeBehaviours();
            finished.Invoke();
        }

        void StartReturn(float seconds)
        {
            if (returning) return;
            returning = true;
            returnTime = 0f;
            returnTotal = Mathf.Max(seconds, 0.01f);
            returnFrom = placed;
            returnFromMix = placedMix;
            Cinematics.SkipUnavailable = true;
        }

        /// <summary>Último fotograma: exactamente la isométrica que el director pondrá en el siguiente.</summary>
        void Finish()
        {
            PlaceIso();
            Release();
            finished.Invoke();
        }

        void Release()
        {
            phase = Phase.Idle;
            leave = false;
            overlay?.Hide();
            SkyOff();
            ReleaseActors();
            ResumeBehaviours();
            playing = Mathf.Max(0, playing - 1);
            if (holdsDirector) director.CinematicActive = false;
            holdsDirector = false;
            if (staged)
            {
                staged = false;
                withBars = true;
                steps.Clear();
                return;
            }
            Cinematics.Playing = false;
            Cinematics.SkipUnavailable = false;
            player.Unlock(this);
            input.SetContext(InputContext.Exploration);
        }

        /// <summary>Los actores vuelven a lo suyo: sin clip puesto a mano, callados y moviéndose otra vez por su cuenta.</summary>
        void ReleaseActors()
        {
            foreach (Transform actor in actors)
            {
                if (actor == null) continue;
                CutsceneActors.Stop(actor);
                CutsceneActors.SetTalking(actor, false);
                CutsceneActors.ClearMoving(actor);
                CutsceneActors.KeepHeldVisible(actor, false);
            }
            actors.Clear();
        }

        void PauseBehaviours()
        {
            wasEnabled = new bool[pausedBehaviours.Length];
            for (int i = 0; i < pausedBehaviours.Length; i++)
            {
                if (pausedBehaviours[i] == null) continue;
                wasEnabled[i] = pausedBehaviours[i].enabled;
                pausedBehaviours[i].enabled = false;
            }
        }

        void ResumeBehaviours()
        {
            if (wasEnabled == null) return;
            for (int i = 0; i < pausedBehaviours.Length; i++)
                if (pausedBehaviours[i] != null && wasEnabled[i]) pausedBehaviours[i].enabled = true;
            wasEnabled = null;
        }

        void OnDisable()
        {
            // La escena se descarga (o se carga otra partida): se suelta el control sin aplicar resultados a un estado que
            // puede ser ya el de otra partida.
            if (phase != Phase.Idle)
            {
                if (director) director.RestoreGameplayDepth();
                Release();
            }
        }

        void OnDestroy()
        {
            if (skyInstance != null) Destroy(skyInstance);
            if (skyTexture != null) Destroy(skyTexture);
        }

        // ---------- Cámara ----------

        void UpdateCamera()
        {
            if (phase == Phase.SkipIn)
            {
                PlaceIso();
                return;
            }
            if (returning)
            {
                float s = Mathf.Clamp01(returnTime / returnTotal);
                if (s >= 1f)
                {
                    PlaceIso();
                    return;
                }
                CameraPose game = GamePose(out float gameMix);
                float fraction = Mathf.SmoothStep(0f, 1f, s);
                if (returnInsideRoom && returnFromMix == 0 && gameMix == 0)
                {
                    Vector3 position = Vector3.Lerp(returnFrom.Position, game.Position, fraction);
                    Vector3 focus = Vector3.Lerp(returnFrom.Focus, game.Focus, fraction);
                    Vector3 toFocus = focus - position;
                    var inside = CameraPose.Perspective(focus, Quaternion.LookRotation(toFocus), toFocus.magnitude,
                        Mathf.Lerp(returnFrom.FieldOfView, game.FieldOfView, fraction));
                    PlaceCamera(inside, 0);
                    return;
                }
                CameraPose back = director.Blend(returnFrom, returnFromMix, game, gameMix, fraction, out float mix);
                PlaceCamera(back, mix);
                return;
            }
            if (talk >= 0)
            {
                CameraPose talking = TalkPose(out float talkMix);
                PlaceCamera(talking, talkMix);
                return;
            }
            // Antes del primer plano la cámara es la del juego.
            if (shot < 0) return;
            CutsceneStep step = steps[shot];
            Run run = runs[shot];
            float local = time - step.start;
            CameraPose pose = ShotPose(step, run, local);
            float pose0 = 0f;
            if (step.blend > 0f && local < step.blend && !Still(step))
                pose = director.Blend(run.blendFrom, run.blendFromMix, pose, 0f, step.curve.Evaluate(Mathf.Clamp01(local / step.blend)), out pose0);
            PlaceCamera(pose, pose0);
        }

        static bool Still(CutsceneStep step) => step.stillWhenReduced && ElBosque.Vfx.Vfx.ReducedMotion;

        static CameraPose ShotPose(CutsceneStep step, Run run, float local)
        {
            Vector3 from = step.from, look = step.lookAt;
            float fov = step.fieldOfView;
            if (step.moves && step.seconds > 0f)
            {
                float u = Still(step) ? 1f : step.curve.Evaluate(Mathf.Clamp01(local / step.seconds));
                from = Vector3.LerpUnclamped(step.from, step.to, u);
                look = Vector3.LerpUnclamped(step.lookAt, step.lookTo, u);
                fov = Mathf.LerpUnclamped(step.fieldOfView, step.fieldOfViewTo, u);
            }
            Vector3 position = ToWorld(step, run, from), focus = ToWorld(step, run, look);
            Vector3 view = focus - position;
            if (view.sqrMagnitude < 1e-4f) view = Vector3.forward;
            return CameraPose.Perspective(focus, Quaternion.LookRotation(view, Vector3.up), view.magnitude, fov);
        }

        static Vector3 ToWorld(CutsceneStep step, Run run, Vector3 v)
        {
            switch (step.frame)
            {
                case CutsceneFrame.Follow: return (step.target == null ? Vector3.zero : Still(step) ? run.origin : step.target.position) + v;
                case CutsceneFrame.Facing: return (step.target != null ? step.target.position : run.origin) + run.right * v.x + Vector3.up * v.y + run.forward * v.z;
                case CutsceneFrame.Pair: return run.origin + run.right * (v.x * run.side) + Vector3.up * v.y + run.forward * (v.z * run.distance);
                default: return v;
            }
        }

        /// <summary>Ejes del plano, quietos desde que empieza: la cámara no se balancea si el actor gira.</summary>
        void SetAxes(CutsceneStep step, Run run)
        {
            run.side = 1f;
            run.forward = Vector3.forward;
            if (step.target != null)
            {
                run.origin = step.target.position;
                run.forward = Flat(step.target.forward);
                if (step.frame == CutsceneFrame.Pair && step.target2 != null)
                {
                    Vector3 toSecond = Flat(step.target2.position - run.origin);
                    run.distance = toSecond.magnitude;
                    if (run.distance > 0.05f) run.forward = toSecond;
                }
            }
            run.forward = run.forward.sqrMagnitude > 1e-6f ? run.forward.normalized : Vector3.forward;
            run.right = Vector3.Cross(Vector3.up, run.forward);
            if (step.frame != CutsceneFrame.Pair || !step.nearSide) return;
            run.side = Vector3.Dot(run.right * step.from.x, gameCamera - run.origin) >= 0f ? 1f : -1f;
            if (!Blocked(step, run)) return;
            run.side = -run.side;
            if (Blocked(step, run)) run.side = -run.side;
        }

        /// <summary>Si algo (una valla, un árbol) tapa la pareja desde ese sitio. Los propios actores no cuentan.</summary>
        bool Blocked(CutsceneStep step, Run run)
        {
            Vector3 camera = ToWorld(step, run, step.from), focus = ToWorld(step, run, step.lookAt);
            Vector3 view = camera - focus;
            int count = Physics.SphereCastNonAlloc(focus, CameraProbe, view.normalized, probeHits, view.magnitude, ~0, QueryTriggerInteraction.Ignore);
            for (int k = 0; k < count; k++)
            {
                Transform hit = probeHits[k].collider.transform;
                if (step.target != null && hit.IsChildOf(step.target)) continue;
                if (step.target2 != null && hit.IsChildOf(step.target2)) continue;
                return true;
            }
            return false;
        }

        /// <summary>
        /// Encuadre de un plano en un instante, sin mezclas, para revisarlo en el editor sin entrar en Play (como
        /// VillageFlyover.Preview). Los actores se toman donde estén en la escena.
        /// </summary>
        public CameraPose Preview(int step, float local)
        {
            var run = new Run();
            gameCamera = director != null ? director.transform.position : Vector3.zero;
            SetAxes(steps[step], run);
            return ShotPose(steps[step], run, local);
        }

        /// <summary>Coloca la cámara. orthoMix: 0 = perspectiva, 1 = ortográfica (igual que el director y que VillageFlyover).</summary>
        void PlaceCamera(CameraPose pose, float orthoMix)
        {
            // La interpolación esférica de la mezcla inclina el horizonte: se conserva la mirada sin alabeo.
            pose.Rotation = Quaternion.LookRotation(pose.Rotation * Vector3.forward, Vector3.up);
            placed = pose;
            placedMix = orthoMix;
            cam.transform.SetPositionAndRotation(pose.Position, pose.Rotation);
            float focus = Vector3.Distance(pose.Position, pose.Focus);
            cam.farClipPlane = farClip > 0f ? Mathf.Min(isoFar, focus + farClip) : isoFar;
            LimitDecor(focus);
            if (orthoMix >= 1f)
            {
                cam.ResetProjectionMatrix();
                cam.orthographic = true;
                cam.orthographicSize = pose.OrthographicSize;
                return;
            }
            cam.orthographic = false;
            cam.fieldOfView = pose.FieldOfView;
            if (orthoMix <= 0f)
            {
                cam.ResetProjectionMatrix();
                return;
            }
            // Ortográfica del mismo encuadre en el foco: el plano del foco no cambia al mezclar.
            float size = pose.OrthographicSize;
            Matrix4x4 ortho = Matrix4x4.Ortho(-size * cam.aspect, size * cam.aspect, -size, size, cam.nearClipPlane, cam.farClipPlane);
            Matrix4x4 perspective = Matrix4x4.Perspective(pose.FieldOfView, cam.aspect, cam.nearClipPlane, cam.farClipPlane);
            var mixed = new Matrix4x4();
            for (int i = 0; i < 16; i++) mixed[i] = Mathf.Lerp(perspective[i], ortho[i], orthoMix);
            cam.projectionMatrix = mixed;
        }

        /// <summary>Exactamente la cámara del juego: la isométrica que pondrá el director, o la TER que acaba de poner.</summary>
        void PlaceIso()
        {
            CameraPose pose = GamePose(out float mix);
            cam.transform.SetPositionAndRotation(pose.Position, pose.Rotation);
            cam.ResetProjectionMatrix();
            cam.orthographic = mix >= 1f;
            if (cam.orthographic) cam.orthographicSize = pose.OrthographicSize;
            else cam.fieldOfView = pose.FieldOfView;
            director.RestoreGameplayDepth();
            placed = pose;
            placedMix = mix;
        }

        /// <summary>La cámara del juego a la que se vuelve: la isométrica, o la TER que el director pone cada fotograma.</summary>
        CameraPose GamePose(out float orthoMix)
        {
            if (director.Target == CameraDirector.Mode.Iso)
            {
                orthoMix = 1f;
                return director.IsoPose;
            }
            orthoMix = 0f;
            return liveGame;
        }

        /// <summary>La pose de la cámara tal como la ha dejado el director (TER), con el foco en el cuerpo del gato.</summary>
        CameraPose CameraFromGame()
        {
            Transform view = cam.transform;
            float distance = Mathf.Max(0.5f, Vector3.Distance(view.position, player.transform.position + Vector3.up * 0.4f));
            return CameraPose.Perspective(view.position + view.forward * distance, view.rotation, distance, cam.fieldOfView);
        }

        /// <summary>En perspectiva solo se dibuja el decorado menudo cercano, como hace el director en TER.</summary>
        void LimitDecor(float focusDistance)
        {
            int layer = LayerMask.NameToLayer(DecorLayer);
            if (layer < 0 || decorDistance <= 0f) return;
            savedLayerDistances.CopyTo(layerDistances, 0);
            layerDistances[layer] = focusDistance + decorDistance;
            cam.layerCullDistances = layerDistances;
        }

        // ---------- Cielo ----------

        /// <summary>
        /// La cámara de Valdara tiene de fondo la penumbra del bosque, que en un plano bajo se vería como un vacío: mientras
        /// dura el corto el fondo es el degradado de la hora, como en el vuelo de bienvenida.
        /// </summary>
        void SkyOn()
        {
            if (skyOn || skyMaterial == null) return;
            if (skyInstance == null) skyInstance = new Material(skyMaterial) { name = skyMaterial.name + " (corto)" };
            skyTexture = VillageFlyover.SkyGradient(skyTexture);
            skyInstance.SetTexture("_MainTex", skyTexture);
            savedSkybox = RenderSettings.skybox;
            savedClearFlags = cam.clearFlags;
            RenderSettings.skybox = skyInstance;
            cam.clearFlags = CameraClearFlags.Skybox;
            skyOn = true;
        }

        void SkyOff()
        {
            if (!skyOn) return;
            RenderSettings.skybox = savedSkybox;
            if (cam != null) cam.clearFlags = savedClearFlags;
            skyOn = false;
        }
    }
}
