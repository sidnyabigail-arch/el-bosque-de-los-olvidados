#if UNITY_EDITOR || DEBUG
using System.Collections;
using System.Linq;
using ElBosque.Cameras;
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
    /// Aceptación de P03 (§13.1, §13.2): diez entradas y salidas de una zona TER con retrocesos en
    /// la puerta, diez inspecciones con cancelaciones, sin cámara bloqueada, sin saltos de tamaño
    /// y sin inversión del movimiento mantenido; además límites de mirada, colisión de cámara,
    /// INS en primera persona desde los ojos del gato (también desde ISO) y transiciones reducidas.
    /// Uso en Play mode: <c>ElBosque.DevTools.P03SelfTest.Run();</c>
    /// </summary>
    public class P03SelfTest : SandboxSelfTest
    {
        static readonly Vector3 OutsideDoor = new Vector3(-6f, 0f, -0.9f);
        // Ritmo máximo de cambio de tamaño en pantalla, en escala logarítmica por segundo. Una
        // transición suave ronda 2–4/s (TER) y hasta ~10/s al acercarse a un objeto en INS;
        // un corte supera los 300/s.
        const float MaxSizeRate = 15f;

        CameraDirector director;
        Camera cam;
        Door door;
        InspectionPoint diary;
        InspectionPoint sign;
        float longestTransition;
        float currentTransition;

        protected override string Title => "P03";

        public static void Run() => Launch<P03SelfTest>();

        protected override IEnumerator Checks()
        {
            director = FindAnyObjectByType<CameraDirector>();
            cam = director.GetComponent<Camera>();
            door = FindAnyObjectByType<Door>();
            InspectionPoint[] points = FindObjectsByType<InspectionPoint>();
            diary = points.First(p => p.PersistentId == "sandbox.diario");
            sign = points.First(p => p.PersistentId == "sandbox.cartel");

            yield return OpenDoor();
            yield return CheckEnterWithHeldInput();
            yield return CheckTerLookLimits();
            yield return CheckTerCollision();
            CheckFullyRetractedTransition();
            yield return CheckExit();
            yield return CheckDoorwayBackAndForth();
            yield return CheckInspectionsFromTer();
            yield return CheckInspectionFromIso();
            yield return CheckReducedTransitions();
        }

        IEnumerator OpenDoor()
        {
            Teleport(new Vector3(-6f, 0f, -0.55f), 0f);
            yield return Frames(3);
            if (!door.IsOpen) yield return Press(GamepadButton.South);
            yield return Wait(0.5f);
            Expect(door.IsOpen, "Puerta de la casa abierta para las pruebas");
        }

        IEnumerator CheckEnterWithHeldInput()
        {
            Teleport(OutsideDoor, 0f);
            yield return WaitFor(Settled, 2f);

            // El stick «arriba-izquierda» de ISO es el norte; en TER significaría noroeste.
            // Si la dirección mundial no se conservara, el gato giraría 45° al cambiar de cámara.
            Vector2 stick = StickFor(Vector3.forward);
            float maxDeviation = 0f;
            var size = new SizeRate();
            bool sawTransition = false;
            int transitionsBefore = director.TransitionsBegun;
            var perspective = new PerspectiveProfile();
            for (float t = 0f; t < 2.2f; t += Time.deltaTime)
            {
                InputSystem.QueueStateEvent(Pad, new GamepadState { leftStick = stick });
                yield return null;
                sawTransition |= director.IsTransitioning;
                perspective.Sample(PerspectiveStrength(), director.IsTransitioning, Time.deltaTime);
                Vector3 velocity = Motor.PlanarVelocity;
                if (velocity.magnitude > 0.3f) maxDeviation = Mathf.Max(maxDeviation, Vector3.Angle(velocity, Vector3.forward));
                size.Sample(CatHeightOnScreen(), Time.deltaTime);
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return WaitFor(Settled, 1f);

            int transitions = director.TransitionsBegun - transitionsBefore;
            Expect(sawTransition && director.Target == CameraDirector.Mode.Ter && transitions == 1,
                $"Al cruzar la puerta se pasa a TER en una sola transición ({director.Target}, {transitions} transición(es))");
            Expect(maxDeviation < 15f, $"La entrada mantenida conserva su dirección mundial (desvío máximo {maxDeviation:0.0}°)");
            Expect(size.Max < MaxSizeRate, $"Sin saltos de tamaño del gato en pantalla (ritmo máximo {size.Max:0.0}/s, límite {MaxSizeRate:0}/s)");
            ExpectSmooth(perspective, "ISO→TER");
            Expect(!cam.orthographic && Mathf.Abs(cam.fieldOfView - 55f) < 0.5f, $"Perspectiva TER de 55° ({cam.fieldOfView:0.0}°)");
            Expect(director.Zone != null && director.Zone.Contains(cam.transform.position, withExitMargin: false),
                $"La cámara TER queda dentro de la casa (cámara {cam.transform.position}, gato {Motor.transform.position})");
            Vector3 viewport = cam.WorldToViewportPoint(Motor.transform.position + Vector3.up * 0.5f);
            Expect(viewport.z > 0f && viewport.x > 0.1f && viewport.x < 0.9f && viewport.y > 0.1f && viewport.y < 0.9f,
                $"Gato visible en TER (viewport {viewport.x:0.00},{viewport.y:0.00})");
            Expect(Reader.Context == InputContext.Exploration && Motor.SpeedScale == 1f, "Tras la transición vuelven la exploración y la velocidad normal");
        }

        IEnumerator CheckTerLookLimits()
        {
            CameraRigTER ter = director.Ter;
            int transitionsBefore = director.TransitionsBegun;
            yield return HoldState(new GamepadState { rightStick = Vector2.right }, 1.5f);
            yield return Wait(0.5f);
            Expect(Mathf.Abs(ter.YawOffset - ter.YawLimit) < 1.5f,
                $"Mirada a la derecha limitada a +{ter.YawLimit:0}° ({ter.YawOffset:0.0}°; transiciones durante la prueba: {director.TransitionsBegun - transitionsBefore}, modo {director.Target})");
            yield return HoldState(new GamepadState { rightStick = Vector2.left }, 2f);
            yield return Wait(0.5f);
            Expect(Mathf.Abs(ter.YawOffset + ter.YawLimit) < 1.5f, $"Mirada a la izquierda limitada a −{ter.YawLimit:0}° ({ter.YawOffset:0.0}°)");
            yield return HoldState(new GamepadState { rightStick = Vector2.down }, 1.5f);
            yield return Wait(0.5f);
            Expect(Mathf.Abs(ter.Pitch - ter.PitchLimits.y) < 1f, $"Mirar abajo se detiene en {ter.PitchLimits.y:0}° ({ter.Pitch:0.0}°)");
            yield return HoldState(new GamepadState { rightStick = Vector2.up }, 2f);
            yield return Wait(0.5f);
            Expect(Mathf.Abs(ter.Pitch - ter.PitchLimits.x) < 1f, $"Mirar arriba se detiene en {ter.PitchLimits.x:0}° ({ter.Pitch:0.0}°)");
            ter.Begin(director.Zone);
        }

        IEnumerator CheckTerCollision()
        {
            // Pegado al muro sur: la cámara querría quedar 2 m detrás, fuera de la casa.
            Teleport(new Vector3(-6.5f, 0f, 0.75f), 0f);
            yield return Wait(0.4f);
            Vector3 pivot = Motor.transform.position + Vector3.up * 0.6f;
            bool clear = !Physics.Linecast(cam.transform.position, pivot, out RaycastHit hit, ~0, QueryTriggerInteraction.Ignore)
                || hit.collider.transform.IsChildOf(Motor.transform);
            Expect(director.Zone.Contains(cam.transform.position, withExitMargin: false) && clear,
                $"Junto a una pared la cámara se acerca sin atravesarla (z cámara {cam.transform.position.z:0.00}, muro interior en 0,35)");
        }

        void CheckFullyRetractedTransition()
        {
            CameraPose outside = director.IsoPose;
            CameraPose tight = CameraPose.Perspective(outside.Focus, Quaternion.identity, 0f, 55f);
            bool finite = true;
            float previousHeight = 0f;
            for (int i = 0; i <= 60; i++)
            {
                float t = i / 60f;
                CameraPose opening = director.Blend(tight, 0f, outside, 1f, t, out float outwardMix);
                CameraPose closing = director.Blend(outside, 1f, tight, 0f, 1f - t, out float inwardMix);
                float height = opening.OrthographicSize * 2f;
                finite &= height >= previousHeight && Mathf.Abs(height - closing.OrthographicSize * 2f) < .001f
                    && Vector3.Distance(opening.Position, closing.Position) < .001f
                    && Mathf.Abs(outwardMix - inwardMix) < .001f && outwardMix >= 0f && outwardMix <= 1f;
                previousHeight = height;
            }
            Expect(finite && Mathf.Abs(previousHeight - outside.VisibleHeight) < .001f,
                "Con la cámara pegada al foco, la transición hacia y desde ISO mantiene una proyección finita y continua");
        }

        IEnumerator CheckExit()
        {
            Teleport(new Vector3(-6f, 0f, 1.2f), 180f);
            yield return WaitFor(Settled, 1.5f);
            var perspective = new PerspectiveProfile();
            yield return Walk(Vector3.back, 3f, () => director.Target == CameraDirector.Mode.Iso && Settled(), perspective);
            ExpectSmooth(perspective, "TER→ISO");
            Expect(cam.orthographic && Mathf.Abs(cam.orthographicSize - 4.75f) < 0.01f, $"Al salir vuelve ISO con el mismo encuadre (tamaño {cam.orthographicSize:0.00})");
            Expect(Reader.Context == InputContext.Exploration && !Motor.IsLocked, "Al salir se recupera el control");
        }

        IEnumerator CheckDoorwayBackAndForth()
        {
            // Diez entradas: las pares llegan a TER y salen; las impares se arrepienten a mitad de la
            // transición, lo que obliga a redirigirla desde la vista actual (§11.8).
            Teleport(OutsideDoor, 0f);
            yield return WaitFor(Settled, 2f);
            longestTransition = 0f;
            int completed = 0;
            int redirected = 0;
            for (int i = 0; i < 10; i++)
            {
                // Se parte siempre del mismo punto: lo que se prueba es la cámara, no esquivar el marco.
                bool turnBack = i % 2 == 1;
                Teleport(OutsideDoor, 0f);
                yield return WaitFor(() => director.Target == CameraDirector.Mode.Iso && Settled(), 2f);
                yield return Walk(Vector3.forward, 3f, () => turnBack ? director.IsTransitioning : director.Target == CameraDirector.Mode.Ter && Settled());
                if (turnBack && director.IsTransitioning) redirected++;
                else if (!turnBack && director.Target == CameraDirector.Mode.Ter) completed++;
                yield return Wait(0.1f);
                yield return Walk(Vector3.back, 3f, () => director.Target == CameraDirector.Mode.Iso && Settled());
                yield return Wait(0.1f);
            }
            yield return WaitFor(Settled, 2f);

            bool consistent = Settled() && Reader.Context == InputContext.Exploration && !Motor.IsLocked
                && cam.orthographic && director.Target == CameraDirector.Mode.Iso;
            Expect(completed == 5 && redirected == 5, $"Diez entradas por la puerta: {completed} completas y {redirected} redirigidas a mitad");
            Expect(longestTransition < 1.6f, $"Ninguna transición queda bloqueada (la más larga duró {longestTransition:0.00} s)");
            Expect(consistent, $"Estado final coherente: {director.Target}, contexto {Reader.Context}");
        }

        IEnumerator CheckInspectionsFromTer()
        {
            Teleport(diary.ActorPosition + Vector3.back * 0.3f, 0f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Ter && Settled(), 2f);
            yield return Frames(3);
            Expect(Same(Interactor.Current, diary) && PromptText() == "Examinar diario", $"Frente a la mesa: {Describe(Interactor.Current)}");

            int fired = 0;
            diary.FirstReadClosed.AddListener(() => fired++);
            int failures = 0;
            string firstFailure = null;
            for (int i = 0; i < 10; i++)
            {
                bool read = i % 2 == 1;
                yield return Press(GamepadButton.South);
                yield return WaitFor(() => director.Target == CameraDirector.Mode.Ins && Settled(), 2f);
                yield return Frames(2);
                string problem = InspectionProblem();
                if (i == 1 && problem == null)
                {
                    yield return HoldState(new GamepadState { rightStick = Vector2.right }, 0.8f);
                    if (Mathf.Abs(director.InspectionYaw - diary.YawLimit) > 0.5f) problem = $"mirada INS sin límite ({director.InspectionYaw:0.0}°)";
                }
                if (read)
                {
                    yield return WaitFor(() => director.Reading && director.Reading.Settled, 2f);
                    yield return Press(GamepadButton.DpadRight);
                }
                yield return Wait(read ? 1.4f : 0.1f);
                if (i == 0 && diary.WasRead) problem ??= "cancelar antes de leer consumió la lectura";

                yield return Press(GamepadButton.East);
                yield return WaitFor(() => director.Target == CameraDirector.Mode.Ter && Settled(), 2f);
                yield return Frames(3);
                problem ??= ReturnProblem();
                if (problem != null)
                {
                    failures++;
                    firstFailure ??= $"inspección {i + 1}: {problem}";
                }
            }
            Expect(failures == 0, failures == 0
                ? "Diez inspecciones (cinco canceladas al instante) entran en INS y vuelven a TER con control"
                : $"{failures} inspección(es) con problemas; primera: {firstFailure}");
            Expect(fired == 1 && diary.WasRead, $"La primera lectura completa dispara su evento una sola vez ({fired})");
        }

        string InspectionProblem()
        {
            if (director.ActiveInspection != diary) return "no entró en INS";
            if (Reader.Context != InputContext.Inspection) return $"contexto {Reader.Context}";
            if (cam.orthographic || Mathf.Abs(cam.fieldOfView - diary.FieldOfView) > 0.5f) return $"proyección INS incorrecta ({cam.fieldOfView:0.0}°)";
            if (!Motor.GetComponentInChildren<Renderer>().forceRenderingOff) return "el cuerpo del gato sigue visible";
            float fromEyes = DistanceFromEyes();
            if (Mathf.Abs(fromEyes - diary.LeanDistance) > 0.01f) return $"la cámara no sale de los ojos del gato ({fromEyes:0.00} m; inclinación {diary.LeanDistance:0.00} m)";
            var root = FindAnyObjectByType<HudView>().Root;
            if (!director.Reading || !root.Q("inspection").ClassListContains("hidden")
                || root.Q("bookControls").ClassListContains("hidden")) return "el diario no muestra los folios en primera persona";
            return null;
        }

        string ReturnProblem()
        {
            if (Reader.Context != InputContext.Exploration) return $"al salir el contexto es {Reader.Context}";
            if (Motor.IsLocked) return "al salir el gato sigue bloqueado";
            if (Motor.GetComponentInChildren<Renderer>().forceRenderingOff) return "al salir el gato sigue oculto";
            if (!Same(Interactor.Current, diary)) return $"el diario dejó de ofrecerse ({Describe(Interactor.Current)})";
            return null;
        }

        IEnumerator CheckInspectionFromIso()
        {
            Teleport(sign.ActorPosition + Vector3.back * 0.3f, 0f);
            yield return WaitFor(() => director.Target == CameraDirector.Mode.Iso && Settled(), 2f);
            yield return Frames(3);
            Expect(Same(Interactor.Current, sign) && PromptText() == "Examinar cartel", $"Frente al cartel: {Describe(Interactor.Current)}");

            var size = new SizeRate();
            Transform board = sign.transform.Find("Tablero");
            InputSystem.QueueStateEvent(Pad, new GamepadState().WithButton(GamepadButton.South));
            for (float t = 0f; t < 1.5f && !(director.Target == CameraDirector.Mode.Ins && Settled()); t += Time.deltaTime)
            {
                yield return null;
                InputSystem.QueueStateEvent(Pad, new GamepadState());
                size.Sample(HeightOnScreen(board.position + Vector3.down * 0.2f, board.position + Vector3.up * 0.2f), Time.deltaTime);
            }
            Expect(director.ActiveInspection == sign && !cam.orthographic, "Desde ISO se entra en INS");
            float fromEyes = DistanceFromEyes();
            Expect(Mathf.Abs(fromEyes - sign.LeanDistance) <= 0.01f, $"INS desde ISO en primera persona: la cámara está a {fromEyes:0.00} m de los ojos del gato");
            Expect(size.Max < MaxSizeRate, $"ISO→INS sin saltos de tamaño del cartel (ritmo máximo {size.Max:0.0}/s)");

            var perspective = new PerspectiveProfile();
            InputSystem.QueueStateEvent(Pad, new GamepadState().WithButton(GamepadButton.East));
            for (float t = 0f; t < 2f && !(director.Target == CameraDirector.Mode.Iso && Settled()); t += Time.deltaTime)
            {
                yield return null;
                InputSystem.QueueStateEvent(Pad, new GamepadState());
                perspective.Sample(PerspectiveStrength(), director.IsTransitioning, Time.deltaTime);
            }
            yield return Frames(2);
            ExpectSmooth(perspective, "INS→ISO");
            Expect(cam.orthographic && Mathf.Abs(cam.orthographicSize - 4.75f) < 0.01f && Reader.Context == InputContext.Exploration,
                "Al salir vuelve ISO ortográfica con control");
        }

        IEnumerator CheckReducedTransitions()
        {
            director.ReducedTransitions = true;
            Teleport(OutsideDoor, 0f);
            yield return WaitFor(Settled, 2f);
            float maxFade = 0f;
            float transitionSeconds = 0f;
            for (float t = 0f; t < 3f && !(director.Target == CameraDirector.Mode.Ter && Settled()); t += Time.deltaTime)
            {
                InputSystem.QueueStateEvent(Pad, new GamepadState { leftStick = StickFor(Vector3.forward) });
                yield return null;
                maxFade = Mathf.Max(maxFade, director.FadeAlpha);
                if (director.IsTransitioning) transitionSeconds += Time.deltaTime;
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            Expect(director.Target == CameraDirector.Mode.Ter && maxFade > 0.9f && transitionSeconds < 0.35f,
                $"Transiciones reducidas: fundido de {transitionSeconds:0.00} s (opacidad máxima {maxFade:0.00}) en lugar del recorrido");
            yield return Walk(Vector3.back, 3f, () => director.Target == CameraDirector.Mode.Iso && Settled());
            director.ReducedTransitions = false;
            Expect(cam.orthographic, "Con transiciones reducidas también se vuelve a ISO");
        }

        // ---------- utilidades ----------

        bool Settled() => director.IsCameraSafe;

        /// <summary>Distancia entre la cámara y los ojos reales del gato ya alineado.</summary>
        float DistanceFromEyes() => Vector3.Distance(cam.transform.position, Motor.transform.Find("Ojos").position);

        /// <summary>Camina hacia una dirección del mundo recalculando el stick con la cámara de cada fotograma.</summary>
        IEnumerator Walk(Vector3 worldDirection, float seconds, System.Func<bool> until = null, PerspectiveProfile perspective = null)
        {
            for (float t = 0f; t < seconds && (until == null || !until()); t += Time.deltaTime)
            {
                InputSystem.QueueStateEvent(Pad, new GamepadState { leftStick = StickFor(worldDirection) });
                yield return null;
                perspective?.Sample(PerspectiveStrength(), director.IsTransitioning, Time.deltaTime);
                currentTransition = director.IsTransitioning ? currentTransition + Time.deltaTime : 0f;
                longestTransition = Mathf.Max(longestTransition, currentTransition);
            }
            InputSystem.QueueStateEvent(Pad, new GamepadState());
            yield return null;
        }

        /// <summary>
        /// Distorsión entre profundidades de la proyección actual, leída de la matriz: 2·tan(fov/2) en
        /// perspectiva, 0 en ortográfica y su valor real con matrices mezcladas. Un objeto a Δ metros
        /// por detrás del foco se ve escalado por 1/(1 + fuerza·Δ/altura visible).
        /// </summary>
        float PerspectiveStrength()
        {
            Matrix4x4 projection = cam.projectionMatrix;
            return -2f * projection[3, 2] / projection[1, 1];
        }

        void ExpectSmooth(PerspectiveProfile profile, string transition)
        {
            string problem = profile.Problem();
            Expect(problem == null, problem == null
                ? $"{transition}: la perspectiva cambia en un solo movimiento suave ({profile.Describe()})"
                : $"{transition}: {problem}");
        }

        /// <summary>
        /// Registra la fuerza de perspectiva por fotograma durante una transición. Un cambio natural
        /// acelera y frena una sola vez; un reajuste al final se ve como una segunda aceleración.
        /// </summary>
        sealed class PerspectiveProfile
        {
            readonly System.Collections.Generic.List<float> strength = new System.Collections.Generic.List<float>();
            readonly System.Collections.Generic.List<float> deltaTimes = new System.Collections.Generic.List<float>();
            readonly System.Collections.Generic.List<bool> transitioning = new System.Collections.Generic.List<bool>();
            float peakSpeed;
            int frames;

            public void Sample(float value, bool inTransition, float deltaTime)
            {
                strength.Add(value);
                deltaTimes.Add(deltaTime);
                transitioning.Add(inTransition);
            }

            public string Describe() => $"{frames} fotogramas, pico {peakSpeed:0.00}/s";

            public string Problem()
            {
                int first = transitioning.IndexOf(true);
                int last = transitioning.LastIndexOf(true);
                if (first < 0) return "no se registró ninguna transición";
                int start = Mathf.Max(0, first - 1);
                int end = Mathf.Min(strength.Count - 1, last + 1);

                var speed = new System.Collections.Generic.List<float>();
                // Cada muestra refleja la cámara del fotograma anterior: el cambio entre dos muestras
                // ocurrió durante el fotograma de la muestra previa, así que se divide por su duración.
                for (int i = start + 1; i <= end; i++)
                    speed.Add(Mathf.Abs(strength[i] - strength[i - 1]) / Mathf.Max(deltaTimes[i - 1], 1e-4f));
                frames = speed.Count;
                if (frames < 4) return $"muy pocos fotogramas ({frames})";

                int peak = 0;
                for (int i = 1; i < frames; i++) if (speed[i] > speed[peak]) peak = i;
                peakSpeed = speed[peak];
                float tolerance = 0.15f * peakSpeed;

                // Un ritmo natural (aceleración y frenada suaves) tiene un pico ≈1,5 veces la media;
                // un reajuste concentra el cambio en uno o dos fotogramas.
                float seconds = 0f;
                for (int i = start; i < end; i++) seconds += deltaTimes[i];
                float average = Mathf.Abs(strength[end] - strength[start]) / Mathf.Max(seconds, 1e-4f);
                if (peakSpeed > 2.5f * average)
                    return $"cambio brusco de perspectiva en el fotograma {peak + 1} de {frames}: {peakSpeed:0.00}/s frente a una media de {average:0.00}/s";

                float floor = peakSpeed;
                for (int i = peak + 1; i < frames; i++)
                {
                    if (speed[i] > floor + tolerance)
                        return $"reajuste de perspectiva al final: tras frenar a {floor:0.00}/s vuelve a {speed[i]:0.00}/s en el fotograma {i + 1} de {frames} (pico {peakSpeed:0.00}/s)";
                    floor = Mathf.Min(floor, speed[i]);
                }
                floor = peakSpeed;
                for (int i = peak - 1; i >= 0; i--)
                {
                    if (speed[i] > floor + tolerance)
                        return $"reajuste de perspectiva al principio: fotograma {i + 1} a {speed[i]:0.00}/s antes de acelerar (pico {peakSpeed:0.00}/s)";
                    floor = Mathf.Min(floor, speed[i]);
                }
                return null;
            }
        }

        float CatHeightOnScreen() => HeightOnScreen(Motor.transform.position, Motor.transform.position + Vector3.up * 0.85f);

        float HeightOnScreen(Vector3 bottom, Vector3 top)
        {
            Vector3 a = cam.WorldToViewportPoint(bottom);
            Vector3 b = cam.WorldToViewportPoint(top);
            if (a.z <= 0f || b.z <= 0f) return -1f;
            return Mathf.Abs(b.y - a.y);
        }

        /// <summary>
        /// Ritmo de cambio del tamaño en pantalla (|Δ ln altura| por segundo). Como en el perfil de
        /// perspectiva, cada cambio se divide por la duración del fotograma en que ocurrió, así que un
        /// tirón del Editor no parece un salto.
        /// </summary>
        sealed class SizeRate
        {
            float previousHeight = -1f;
            float previousDelta;

            public float Max { get; private set; }

            public void Sample(float height, float deltaTime)
            {
                if (height > 0f && previousHeight > 0f && previousDelta > 0f)
                    Max = Mathf.Max(Max, Mathf.Abs(Mathf.Log(height / previousHeight)) / previousDelta);
                previousHeight = height;
                previousDelta = deltaTime;
            }
        }
    }
}
#endif
