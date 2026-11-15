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
        InputAction[] buttons;
        readonly HashSet<InputAction> waitingRelease = new HashSet<InputAction>();
        readonly Dictionary<(InputAction, InputDeviceKind), string> glyphs = new Dictionary<(InputAction, InputDeviceKind), string>();

        public InputContext Context { get; private set; } = InputContext.Exploration;
        public InputDeviceKind LastDevice { get; private set; } = InputDeviceKind.KeyboardMouse;
        public event Action<InputContext> ContextChanged;
        public event Action<InputDeviceKind> DeviceChanged;

        public bool IsGameplay => Context == InputContext.Exploration || Context == InputContext.Combat;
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
        public bool ResonatePressedThisFrame => IsGameplay && Pressed(resonate);
        /// <summary>Abre el cuaderno en exploración y lo cierra desde el propio panel.</summary>
        public bool NotebookPressedThisFrame => (IsGameplay || Context == InputContext.Menu) && Pressed(notebook);
        public bool ConfirmPressedThisFrame => IsInteraction && Pressed(confirm);
        public bool CancelPressedThisFrame => IsInteraction && Pressed(cancel);
        public Vector2 Navigate => IsInteraction ? navigate.ReadValue<Vector2>() : Vector2.zero;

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

        void Update() => waitingRelease.RemoveWhere(action => !action.IsPressed());

        public void SetContext(InputContext context)
        {
            if (context == Context) return;
            Context = context;
            // Lo que estaba pulsado al cambiar pertenece al contexto anterior: no cuenta hasta soltarlo.
            // Evita que el E que cierra un diálogo vuelva a abrirlo en el mismo fotograma.
            foreach (InputAction button in buttons)
            {
                if (button.IsPressed()) waitingRelease.Add(button);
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
            LastDevice = kind;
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
