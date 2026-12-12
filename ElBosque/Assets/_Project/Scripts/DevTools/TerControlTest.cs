#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.UI;
using UnityEngine.UIElements;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

namespace ElBosque.DevTools
{
    public sealed class TerControlTest : RecorridoConMandoTest
    {
        static string folder;
        static bool before;
        protected override string Title => "Movimiento y órbita TER";
        protected override string OutputFolder => folder;
        public static void Run(string output, bool baseline)
        {
            folder = output;
            before = baseline;
            Directory.CreateDirectory(folder);
            Launch<TerControlTest>();
        }

        void Metric(bool pass, string description)
        {
            if (before) Log("Referencia · " + description);
            else Check(pass, description);
        }

        // En perfil de prueba aislado: abre el menú real, cambia el ajuste y recarga la partida.
        IEnumerator CheckReducedMenu()
        {
            bool original = GameSettings.ReducedMotion;
            try
            {
                yield return Press(GamepadButton.Start);
                var panel = FindAnyObjectByType<PauseMenuView>().GetComponent<UIDocument>().rootVisualElement;
                foreach (string name in new[] { "Opciones", "Movimiento reducido" })
                {
                    bool Selected() => panel.Query<Label>().ToList().Any(label =>
                        label.text.StartsWith("›") && label.text.Contains(name));
                    for (int i=0; !Selected() && i<14; i++) yield return Press(GamepadButton.DpadDown);
                    if (!Check(Selected(), "El mando selecciona " + name)) yield break;
                    yield return Press(GamepadButton.South);
                }
                yield return Press(GamepadButton.Start);
                if (!Check(GameSettings.ReducedMotion != original && ElBosque.Vfx.Vfx.ReducedMotion != original,
                           "El interruptor del menú aplica la preferencia al juego")) yield break;
                yield return Reload("Opción de movimiento reducido");
                Check(!blocked && GameSettings.ReducedMotion != original && director.ReducedTransitions == !original,
                      "La escena recargada conserva la preferencia y su encuadre reducido");
            }
            finally
            {
                GameSettings.ReducedMotion = original;
                GameSettings.Save();
            }
        }

        protected override IEnumerator Checks()
        {
            Bind();
            var zone = CameraZone.All.First(z => z.ZoneId == "cumbres.Mirador");
            var ledge = zone.transform.position - Vector3.up * 1.32f;
            Teleport(ledge,zone.BaseYaw);
            yield return WaitFor(() => director.Zone == zone && director.IsCameraSafe, 5);
            if (!Check(director.Zone == zone, "El mirador transitable entra en TER")) yield break;
            var ter = director.Ter;
            yield return HoldState(new GamepadState {rightStick=Vector2.right},.32f);
            yield return Wait(.45f);
            float full = ter.YawOffset;
            ter.Begin(zone);
            yield return HoldState(new GamepadState {rightStick=Vector2.right*.45f},.32f);
            yield return Wait(.45f);
            Metric(full > 20 && ter.YawOffset > 2 && ter.YawOffset < full*.34f,
                $"Mirador · giro pleno {full:F1}°, stick al 45 % {ter.YawOffset:F1}°");
            ter.Begin(zone);
            var routing = InputSystem.settings.editorInputBehaviorInPlayMode;
            var background = InputSystem.settings.backgroundBehavior;
            InputSystem.settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            var mouse = InputSystem.AddDevice<Mouse>();
            var keys = InputSystem.AddDevice<Keyboard>();
            try
            {
                var start = Motor.transform.position;
                InputSystem.QueueStateEvent(keys,new KeyboardState(Key.W));
                for (int i=0; i<5; i++)
                {
                    InputSystem.QueueDeltaStateEvent(mouse.delta,new Vector2(20,4));
                    yield return null;
                }
                yield return Wait(.16f);
                InputSystem.QueueStateEvent(keys,new KeyboardState());
                yield return Wait(.45f);
                float walked = Flat(Motor.transform.position-start).magnitude;
                Check(ter.YawOffset > 5 && ter.Pitch < 8 && walked > .1f,
                    $"Mirador · W y ratón: {walked:F2} m; yaw {ter.YawOffset:F1}°, pitch {ter.Pitch:F1}°");
            }
            finally
            {
                InputSystem.RemoveDevice(keys);
                InputSystem.RemoveDevice(mouse);
                InputSystem.settings.backgroundBehavior = background;
                InputSystem.settings.editorInputBehaviorInPlayMode = routing;
            }

            yield return HoldState(new GamepadState {rightStick=Vector2.right},1.15f);
            yield return Wait(.55f);
            Check(Mathf.Abs(ter.YawOffset-ter.YawLimit)<2, $"Límite interior {ter.YawOffset:F1}°");
            Reader.SetContext(InputContext.Dialogue);
            float hold = ter.YawOffset;
            yield return HoldState(new GamepadState {rightStick=Vector2.left},.35f);
            Check(Mathf.Abs(ter.YawOffset-hold)<1,"La conversación conserva el encuadre");
            Reader.SetContext(InputContext.Exploration);

            yield return SceneManager.LoadSceneAsync("Valdara");
            yield return Frames(4);
            Bind();
            Vector3 Ground(float x, float z)
            {
                var origin = new Vector3(x, 6f, z);
                foreach (var hit in Physics.RaycastAll(origin, Vector3.down, 12, ~0, QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
                    if (hit.normal.y > .85f && Motor.IsSpaceFree(hit.point + Vector3.up * .10f)) return hit.point + Vector3.up * .10f;
                throw new System.InvalidOperationException("Sin suelo libre en "+origin);
            }
            var clearing = Ground(-4.6f,-122.4f);
            Teleport(clearing,0);
            yield return WaitFor(() => director.Zone && director.Zone.OpenAir && director.IsCameraSafe, 6);
            if (!Check(director.Zone && director.Zone.OpenAir,"El claro del sendero entra en TER exterior")) yield break;
            yield return Wait(.45f);
            ter = director.Ter;
            float initial = ter.YawOffset;
            var feet = Motor.transform.position;
            yield return Hold(Vector2.right,1.05f);
            float drift = Mathf.DeltaAngle(initial,ter.YawOffset);
            Metric(Mathf.Abs(drift)<2 && Flat(Motor.transform.position-feet).magnitude>.6f,
                $"Paso lateral exterior {Flat(Motor.transform.position-feet).magnitude:F2} m; giro involuntario {drift:F1}°");
            Teleport(clearing,0);
            ter.Begin(director.Zone);
            var both = new GamepadState {leftStick=Vector2.up,rightStick=Vector2.right};
            yield return HoldState(new GamepadState {leftStick=Vector2.up},.12f,false);
            // Misma captura del rumbo que ejecuta el director al cruzar un umbral manteniendo avance.
            Motor.LatchMovementBasis();
            yield return HoldState(both,.52f,false);
            float difference = Vector3.Angle(Motor.WorldDirection(Vector2.up),Flat(View.transform.forward));
            Metric(difference<4,$"Dos sticks con rumbo de entrada mantenido · desfase rumbo/vista {difference:F1}°");
            yield return Hold(Vector2.zero,.1f);
            bool reduced = ElBosque.Vfx.Vfx.ReducedMotion;
            try
            {
                ElBosque.Vfx.Vfx.ReducedMotion = true;
                Teleport(Ground(3,-126),18);
                ter.Begin(director.Zone);
                float startYaw = ter.YawOffset;
                yield return Hold(Vector2.up,.85f);
                float automatic = Mathf.DeltaAngle(startYaw,ter.YawOffset);
                Metric(Mathf.Abs(automatic)<1, $"Movimiento reducido en una curva: giro automático {automatic:F1}°");
            }
            finally { ElBosque.Vfx.Vfx.ReducedMotion = reduced; }
            Teleport(clearing,0);
            ter.Begin(director.Zone);
            yield return HoldState(new GamepadState {rightStick=Vector2.right},2f);
            yield return Wait(.48f);
            Check(ter.YawOffset > 180,$"Órbita exterior continua {ter.YawOffset:F1}°");
            if (!before) yield return CheckReducedMenu();
        }
    }
}
#endif
