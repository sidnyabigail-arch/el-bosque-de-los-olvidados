using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace ElBosque.Player
{
    /// <summary>
    /// Único punto de lectura de ElBosqueControls. Filtra cada acción según el
    /// <see cref="InputContext"/> activo, de modo que E/A avanza un diálogo sin interactuar
    /// con el mundo y Esc/B cierra una interacción sin esquivar (§10.7).
    /// </summary>
    [DefaultExecutionOrder(-100)]
    public class PlayerInputReader : MonoBehaviour
    {
        [SerializeField] InputActionAsset actions;

        InputAction move;
        InputAction run;
        InputAction interact;
        InputAction attack;
        InputAction dodge;
        InputAction resonate;
        InputAction notebook;
        InputAction lookDelta;
        InputAction lookStick;
        InputAction confirm;
        InputAction cancel;
        InputAction navigate;
        InputAction pause;
        InputAction[] buttons;
        // Contexto de debajo de la pausa. Lo que otro sistema pida mientras el menú está abierto se guarda aquí y
        // se aplica al reanudar: así nadie deja el juego en un contexto que ya no toca.
        InputContext resumeContext = InputContext.Exploration;
        readonly HashSet<InputAction> waitingRelease = new HashSet<InputAction>();
        readonly Dictionary<(InputAction, InputDeviceKind), string> glyphs = new Dictionary<(InputAction, InputDeviceKind), string>();

        public InputContext Context { get; private set; } = InputContext.Exploration;
        static InputDeviceKind mostRecentDevice;
        public InputDeviceKind LastDevice { get; private set; }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetDevice() => mostRecentDevice = InputDeviceKind.KeyboardMouse;
        public event Action<InputContext> ContextChanged;
        public event Action<InputDeviceKind> DeviceChanged;

        public bool IsGameplay => Context == InputContext.Exploration || Context == InputContext.Combat;
        /// <summary>Menú de pausa abierto (<see cref="Pause"/>): ninguna acción del juego se lee hasta <see cref="Resume"/>.</summary>
        public bool IsPaused => Context == InputContext.Pause;
        /// <summary>Contexto al que se vuelve al cerrar la pausa; fuera de ella, el actual.</summary>
        public InputContext ResumeContext => IsPaused ? resumeContext : Context;
        /// <summary>Exploración o combate contando lo que hay debajo de la pausa: es lo que mira el guardado.</summary>
        public bool IsGameplayIgnoringPause => ResumeContext == InputContext.Exploration || ResumeContext == InputContext.Combat;
        bool IsInteraction => Context == InputContext.Dialogue || Context == InputContext.Inspection
            || Context == InputContext.Menu || Context == InputContext.Cinematic;
        // En una transición de cámara se puede seguir caminando; los botones esperan (§11.4).
        bool CanMove => IsGameplay || Context == InputContext.Transition;

        public Vector2 Move => CanMove ? move.ReadValue<Vector2>() : Vector2.zero;
        public bool RunHeld => CanMove && run.IsPressed();
        public bool RunPressedThisFrame => CanMove && Pressed(run);
        bool CanLook => IsGameplay || Context == InputContext.Inspection;
        /// <summary>Mirada con ratón en TER e INS: píxeles de este fotograma.</summary>
        public Vector2 LookDelta => CanLook ? lookDelta.ReadValue<Vector2>() : Vector2.zero;
        /// <summary>Mirada con stick en TER e INS: −1..1, se escala por tiempo.</summary>
        public Vector2 LookStick => CanLook ? lookStick.ReadValue<Vector2>() : Vector2.zero;
        public bool InteractPressedThisFrame => IsGameplay && Pressed(interact);
        public bool InteractHeld => IsGameplay && Held(interact);
        public bool AttackPressedThisFrame => IsGameplay && Pressed(attack);
        public bool DodgePressedThisFrame => IsGameplay && Pressed(dodge);
        public bool ResonateHeld => IsGameplay && Held(resonate);
        public bool ResonatePressedThisFrame => IsGameplay && Pressed(resonate);
        /// <summary>Abre el cuaderno en exploración y lo cierra desde el propio panel.</summary>
        public bool NotebookPressedThisFrame => (IsGameplay || Context == InputContext.Menu) && Pressed(notebook);
        public bool ConfirmPressedThisFrame => IsInteraction && Pressed(confirm);
        public bool CancelPressedThisFrame => IsInteraction && Pressed(cancel);
        public Vector2 Navigate => IsInteraction ? navigate.ReadValue<Vector2>() : Vector2.zero;
        /// <summary>
        /// Esc / Start (§10.1, «Esc cuando no hay otra interacción que cerrar»): abre la pausa en exploración y combate
        /// (si llega en una transición de cámara, el menú la espera) y la cierra desde el propio menú. En diálogos,
        /// inspecciones, paneles y cinemáticas no cuenta: allí Esc sigue siendo Cancelar.
        /// </summary>
        public bool PausePressedThisFrame => (IsGameplay || IsPaused || Context == InputContext.Transition) && Pressed(pause);
        // Solo el menú de pausa lee con estas. Confirmar, Cancelar y Navegar siguen apagados para los demás lectores
        // mientras está abierto: un diálogo o una cinemática no avanzan por lo que se pulsa en el menú.
        public bool PauseConfirmPressedThisFrame => IsPaused && Pressed(confirm);
        public bool PauseCancelPressedThisFrame => IsPaused && Pressed(cancel);
        public Vector2 PauseNavigate => IsPaused ? navigate.ReadValue<Vector2>() : Vector2.zero;

        public string InteractGlyph => Glyph(interact);
        public string RunGlyph => Glyph(run);
        public string ConfirmGlyph => Glyph(confirm);
        public string CancelGlyph => Glyph(cancel);
        public string AttackGlyph => Glyph(attack);
        public string DodgeGlyph => Glyph(dodge);
        public string ResonateGlyph => Glyph(resonate);
        public string NotebookGlyph => Glyph(notebook);

        void Awake()
        {
            LastDevice = mostRecentDevice;
            InputActionMap player = actions.FindActionMap("Player", throwIfNotFound: true);
            InputActionMap interaction = actions.FindActionMap("Interaction", throwIfNotFound: true);
            move = player.FindAction("Move", throwIfNotFound: true);
            run = player.FindAction("Run", throwIfNotFound: true);
            interact = player.FindAction("Interact", throwIfNotFound: true);
            attack = player.FindAction("Attack", throwIfNotFound: true);
            dodge = player.FindAction("Dodge", throwIfNotFound: true);
            resonate = player.FindAction("Resonate", throwIfNotFound: true);
            notebook = player.FindAction("Notebook", throwIfNotFound: true);
            lookDelta = player.FindAction("LookDelta", throwIfNotFound: true);
            lookStick = player.FindAction("LookStick", throwIfNotFound: true);
            confirm = interaction.FindAction("Confirm", throwIfNotFound: true);
            cancel = interaction.FindAction("Cancel", throwIfNotFound: true);
            navigate = interaction.FindAction("Navigate", throwIfNotFound: true);
            pause = player.FindAction("Pause", throwIfNotFound: true);

            var list = new List<InputAction>();
            foreach (InputActionMap map in actions.actionMaps)
            {
                foreach (InputAction action in map.actions)
                {
                    if (action.type == InputActionType.Button) list.Add(action);
                }
            }
            buttons = list.ToArray();
        }

        // Los dos mapas quedan siempre activos: el filtrado por contexto es lo que decide.
        // Así una tecla mantenida durante un cambio de contexto sigue leyéndose bien.
        void OnEnable()
        {
            actions.Enable();
            foreach (InputActionMap map in actions.actionMaps) map.actionTriggered += TrackDevice;
        }

        void OnDisable()
        {
            foreach (InputActionMap map in actions.actionMaps) map.actionTriggered -= TrackDevice;
            actions.Disable();
        }

        void Update() => waitingRelease.RemoveWhere(action => !action.IsPressed() && !action.WasPressedThisFrame());

        public void SetContext(InputContext context)
        {
            // A la pausa solo se entra con Pause(). Quien «vuelva al contexto anterior» y se encuentre la pausa vuelve a explorar.
            if (context == InputContext.Pause) context = InputContext.Exploration;
            if (IsPaused)
            {
                resumeContext = context;
                return;
            }
            Apply(context);
        }

        /// <summary>Abre la pausa: guarda el contexto actual y deja apagadas todas las acciones del juego.</summary>
        public void Pause()
        {
            if (IsPaused) return;
            resumeContext = Context;
            Apply(InputContext.Pause);
        }

        /// <summary>Cierra la pausa y vuelve al contexto guardado (o al último que otro sistema pidiera durante ella).</summary>
        public void Resume()
        {
            if (IsPaused) Apply(resumeContext);
        }

        void Apply(InputContext context)
        {
            if (context == Context) return;
            Context = context;
            // Una pulsación corta puede empezar y terminar entre dos fotogramas.
            // Escape pertenece a la ficha que acaba de cerrar, aunque también esté asociado a Pausa.
            foreach (InputAction button in buttons)
            {
                if (button.IsPressed() || button.WasPressedThisFrame()) waitingRelease.Add(button);
            }
            ContextChanged?.Invoke(context);
        }

        bool Pressed(InputAction action) => action.WasPressedThisFrame() && !waitingRelease.Contains(action);

        bool Held(InputAction action) => action.IsPressed() && !waitingRelease.Contains(action);

        void TrackDevice(InputAction.CallbackContext context)
        {
            InputDevice device = context.control?.device;
            InputDeviceKind kind;
            if (device is Gamepad) kind = InputDeviceKind.Gamepad;
            else if (device is Keyboard || device is Mouse) kind = InputDeviceKind.KeyboardMouse;
            else return;
            if (kind == LastDevice) return;
            mostRecentDevice = LastDevice = kind;
            DeviceChanged?.Invoke(kind);
        }

        string Glyph(InputAction action)
        {
            if (glyphs.TryGetValue((action, LastDevice), out string glyph)) return glyph;
            string group = LastDevice == InputDeviceKind.Gamepad ? "Gamepad" : "Keyboard&Mouse";
            glyph = action.GetBindingDisplayString(group: group);
            int separator = glyph.IndexOf(" | ", StringComparison.Ordinal);
            if (separator >= 0) glyph = glyph.Substring(0, separator);
            glyph = Readable(glyph);
            glyphs[(action, LastDevice)] = glyph;
            return glyph;
        }

        /// <summary>Algunas teclas se nombran con su carácter (Escape es 0x1B), que la fuente no dibuja.</summary>
        static string Readable(string glyph)
        {
            switch (glyph)
            {
                case "\u001b": return "Esc";
                case "\r":
                case "\n": return "Enter";
                case "\t": return "Tab";
                case " ": return "Espacio";
                case "Left Shift":
                case "Shift": return "Mayús";
                default: return glyph;
            }
        }
    }
}
