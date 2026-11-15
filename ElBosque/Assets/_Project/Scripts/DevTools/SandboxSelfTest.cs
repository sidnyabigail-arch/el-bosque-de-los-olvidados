#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.Text;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Base de las autopruebas del sandbox: conduce al gato con un mando virtual y acumula un
    /// informe legible. Uso en Play mode: <c>P0xSelfTest.Run();</c> y leer <see cref="Report"/>
    /// cuando <see cref="Finished"/> sea true. Cada prueba espera una sesión de Play recién iniciada.
    /// Mientras corre, los dispositivos reales quedan desactivados: solo cuenta el mando virtual.
    /// </summary>
    public abstract class SandboxSelfTest : MonoBehaviour
    {
        public static string Report { get; private set; } = "sin ejecutar";
        public static bool Finished { get; private set; }

        protected Gamepad Pad { get; private set; }
        protected CatMotor Motor { get; private set; }
        protected Interactor Interactor { get; private set; }
        protected PlayerInputReader Reader { get; private set; }
        protected Camera View { get; private set; }

        readonly StringBuilder log = new StringBuilder();
        readonly System.Collections.Generic.List<InputDevice> silencedDevices = new System.Collections.Generic.List<InputDevice>();
        int failures;

        protected abstract string Title { get; }

        protected abstract IEnumerator Checks();

        protected static void Launch<T>() where T : SandboxSelfTest
        {
            Finished = false;
            Report = "en curso";
            new GameObject(typeof(T).Name).AddComponent<T>();
        }

        IEnumerator Start()
        {
            // Una carga de partida recarga la escena: la prueba debe sobrevivir y volver a enlazarse.
            DontDestroyOnLoad(gameObject);
            Rebind();
            SilenceRealDevices();
            Pad = InputSystem.AddDevice<Gamepad>($"{Title} mando virtual");

            yield return Hold(Vector2.zero, 0.5f);
            yield return Checks();

            InputSystem.RemoveDevice(Pad);
            RestoreRealDevices();
            log.Insert(0, failures == 0 ? $"{Title} OK\n" : $"{Title} con {failures} fallo(s)\n");
            Report = log.ToString();
            Finished = true;
            Debug.Log($"[{GetType().Name}]\n{Report}");
            Destroy(gameObject);
        }

        void OnDestroy() => RestoreRealDevices();

        void SilenceRealDevices()
        {
            foreach (InputDevice device in InputSystem.devices)
            {
                if (!device.enabled) continue;
                InputSystem.DisableDevice(device);
                silencedDevices.Add(device);
            }
        }

        void RestoreRealDevices()
        {
            foreach (InputDevice device in silencedDevices)
            {
                if (device.added) InputSystem.EnableDevice(device);
            }
            silencedDevices.Clear();
        }

        /// <summary>Vuelve a localizar al gato y la cámara (tras cargar una partida).</summary>
        protected void Rebind()
        {
            Motor = FindAnyObjectByType<CatMotor>();
            Interactor = Motor.GetComponent<Interactor>();
            Reader = Motor.GetComponent<PlayerInputReader>();
            View = Camera.main;
        }

        // ---------- entrada simulada ----------

        protected IEnumerator Hold(Vector2 stick, float seconds, bool run = false, bool release = true)
        {
            var state = new GamepadState { leftStick = stick };
            if (run) state = state.WithButton(GamepadButton.LeftStick);
            yield return HoldState(state, seconds, release);
        }

        protected IEnumerator HoldState(GamepadState state, float seconds, bool release = true)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                InputSystem.QueueStateEvent(Pad, state);
                yield return null;
            }
            if (!release) yield break;
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return null;
        }

        protected IEnumerator Press(GamepadButton button)
        {
            InputSystem.QueueStateEvent(Pad, new GamepadState().WithButton(button));
            yield return null;
            yield return null;
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return null;
        }

        protected static IEnumerator Frames(int count)
        {
            for (int i = 0; i < count; i++) yield return null;
        }

        protected static IEnumerator Wait(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
        }

        /// <summary>Espera hasta que se cumpla la condición o se agote el tiempo; no falla por sí sola.</summary>
        protected static IEnumerator WaitFor(System.Func<bool> condition, float timeout)
        {
            for (float t = 0f; t < timeout && !condition(); t += Time.deltaTime) yield return null;
        }

        // ---------- utilidades ----------

        /// <summary>Stick que mueve al gato en la dirección de mundo indicada, según la cámara actual.</summary>
        protected Vector2 StickFor(Vector3 world)
        {
            Vector3 forward = Motor.WorldDirection(Vector2.up);
            Vector3 right = Motor.WorldDirection(Vector2.right);
            return new Vector2(Vector3.Dot(world, right), Vector3.Dot(world, forward)).normalized;
        }

        protected void Teleport(Vector3 position, float yaw) => Motor.Teleport(position, Quaternion.Euler(0f, yaw, 0f));

        protected static float YawTowards(Vector3 from, Vector3 to) => Mathf.Atan2(to.x - from.x, to.z - from.z) * Mathf.Rad2Deg;

        protected static bool Same(IInteractable a, IInteractable b) => ReferenceEquals(a, b);

        protected static string Describe(IInteractable target) => target == null ? "ninguno" : $"«{target.Prompt}»";

        /// <summary>Texto que muestra ahora el indicador del HUD, o null si está oculto.</summary>
        protected static string PromptText()
        {
            VisualElement root = FindAnyObjectByType<HudView>().Root;
            if (root.Q("prompt").ClassListContains("hidden")) return null;
            return root.Q<Label>("promptText").text;
        }

        protected void Expect(bool ok, string message)
        {
            if (!ok) failures++;
            log.AppendLine($"{(ok ? "OK   " : "FALLO")} {message}");
        }
    }
}
#endif
