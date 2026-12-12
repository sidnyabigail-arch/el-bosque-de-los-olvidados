#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Prueba dirigida de «Pueblo vivo · Timo en el taller» (R8b). Una sola pasada: antes del pliegue (chispa, respingo, risa, 3 líneas,
    /// 5–15 s, sin objetivo en el HUD), después del pliegue (rueda y etiqueta), persistencia de lo consumido (Export/Import de GameState),
    /// y que C06 no se rompe. Las capturas se hacen con el gato en cuadro. Se lanza con ElBosque.DevTools.PuebloVivoTimoTest.Run(carpeta).
    /// </summary>
    public class PuebloVivoTimoTest : SandboxSelfTest
    {
        static string output;
        CameraDirector director;
        DialogueRunner talk;

        protected override string Title => "Timo en el taller";

        public static void Run(string directory)
        {
            output = directory;
            Directory.CreateDirectory(output);
            Launch<PuebloVivoTimoTest>();
        }

        IEnumerator Photo(string name)
        {
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(output, name + ".png"));
            yield return Frames(2);
        }

        /// <summary>Pone al gato delante del interactuable (por distintos lados y distancias) hasta que queda en foco.</summary>
        IEnumerator Focus(Interactable target, float ground)
        {
            foreach (float distance in new[] { .75f, .6f, .9f, .5f })
            {
                foreach (float yaw in new[] { 0f, -25f, 25f, 180f, 90f, -90f })
                {
                    Vector3 p = target.InteractionPoint - Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * distance;
                    p.y = ground;
                    Teleport(p, yaw);
                    yield return Wait(.32f);
                    yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay, 4f);
                    if (Same(Interactor.Current, target)) yield break;
                }
            }
        }

        /// <summary>Lee la conversación como un jugador: una pulsación cada ~2,2 s. Devuelve cuántas líneas distintas salieron.</summary>
        IEnumerator Read(List<string> lines, float pace = 2.2f)
        {
            float guard = 40f;
            float nextPress = Time.time + pace;
            while (talk.IsRunning && guard > 0f)
            {
                string text = talk.CurrentLine != null ? talk.CurrentLine.text : "";
                if (!string.IsNullOrEmpty(text) && (lines.Count == 0 || lines[lines.Count - 1] != text)) lines.Add(text);
                if (Time.time >= nextPress)
                {
                    yield return Press(GamepadButton.South);
                    nextPress = Time.time + pace;
                }
                guard -= Time.deltaTime;
                yield return null;
            }
        }

        protected override IEnumerator Checks()
        {
            director = FindAnyObjectByType<CameraDirector>();
            talk = FindAnyObjectByType<DialogueRunner>();
            Expect(director != null && talk != null, "La escena tiene CameraDirector y DialogueRunner.");
            if (director == null || talk == null) yield break;

            // Recorrido previo mínimo: Timo ya está en el taller y todavía no hay pliegue.
            GameState.SetFlag("bienvenida_valdara", true);
            GameState.SetFlag("llegada_plaza", true);
            GameState.SetFlag("pip_desplazado", false);
            GameState.SetFlag("nara_rutas_leidas", false);
            // Con la partida cargada puede arrancar un corto al entrar (el de Pip): se espera a que termine y vuelva el mando.
            yield return Wait(2f);
            yield return WaitFor(() => !Cutscene.AnyPlaying && !talk.IsRunning && Reader.IsGameplay, 60f);
            yield return Wait(1f);
            Expect(!Cutscene.AnyPlaying && Reader.IsGameplay, "No queda ningún corto en pantalla antes de empezar.");

            var machine = FindAnyObjectByType<PuebloVivoTimoAparato>(FindObjectsInactive.Include);
            var wheelVerb = FindAnyObjectByType<PuebloVivoTimoRueda>(FindObjectsInactive.Include);
            Expect(machine != null && wheelVerb != null, "Están el aparato y el verbo de la rueda en Valdara (menú «Pueblo vivo/Timo» aplicado).");
            if (machine == null || wheelVerb == null) yield break;
            var set = machine.transform.root.GetComponentsInChildren<Transform>(true).First(t => t.name == "Pueblo vivo - Timo en el taller");
            Transform machineBody = machine.transform.parent;
            float ground = machineBody.position.y;
            Expect(set.gameObject.activeInHierarchy, "Con llegada_plaza el taller de Timo se ve (aparato, mesa y herramientas).");
            Expect(machine.gameObject.activeInHierarchy, "El aparato está activo.");
            Expect(!wheelVerb.gameObject.activeInHierarchy, "La rueda todavía no está (llega con el pliegue).");

            // ---------- ANTES DEL PLIEGUE ----------
            string objectiveBefore = Notebook.Objective;
            yield return Focus(machine, ground);
            Expect(Same(Interactor.Current, machine), "El gato ve el verbo del hueco (en foco: " + Describe(Interactor.Current) + ").");
            Expect(PromptText() == null || PromptText().Contains("hueco"), "El indicador dice «" + PromptText() + "».");
            yield return Photo("antes-01-aparato-con-gato");

            var systems = machine.transform.parent.GetComponentsInChildren<ParticleSystem>(true);
            var sparks = systems.First(p => p.name == "Chispas");
            var halo = systems.First(p => p.name == "Destello");
            var flash = machine.transform.parent.GetComponentsInChildren<Light>(true).First(l => l.name == "Luz de la chispa");
            var catAnimator = Motor.GetComponentInChildren<Animator>(true);
            float t0 = Time.time, firstLine = -1f, peakLight = 0f;
            int peakParticles = 0, peakHalo = 0;
            bool sawImpact = false, shotSpark = false, shotTalk = false;
            var lines = new List<string>();
            yield return Press(GamepadButton.South);
            float guard = 40f, nextPress = float.MaxValue;
            while ((machine.IsRunning || talk.IsRunning) && guard > 0f)
            {
                peakLight = Mathf.Max(peakLight, flash.intensity);
                peakParticles = Mathf.Max(peakParticles, sparks.particleCount);
                peakHalo = Mathf.Max(peakHalo, halo.particleCount);
                if (catAnimator != null && catAnimator.GetCurrentAnimatorStateInfo(0).IsName("Impacto")) sawImpact = true;
                if (!shotSpark && halo.particleCount > 0) { shotSpark = true; yield return Photo("antes-02-chispa"); }
                if (talk.IsRunning)
                {
                    if (firstLine < 0f) { firstLine = Time.time - t0; nextPress = Time.time + 2.2f; }
                    string text = talk.CurrentLine != null ? talk.CurrentLine.text : "";
                    if (!string.IsNullOrEmpty(text) && (lines.Count == 0 || lines[lines.Count - 1] != text)) lines.Add(text);
                    if (!shotTalk) { shotTalk = true; yield return Wait(.4f); yield return Photo("antes-03-timo-habla"); }
                    if (Time.time >= nextPress) { yield return Press(GamepadButton.South); nextPress = Time.time + 2.2f; }
                }
                guard -= Time.deltaTime;
                yield return null;
            }
            float total = Time.time - t0;
            Expect(peakHalo > 0, $"La chispa destella con su halo de partículas (máximo {peakHalo}).");
            Expect(peakLight > .2f && peakLight < 1f, $"La luz de la chispa se queda corta, sin encender al gato (máximo {peakLight:0.00}, alcance {flash.range:0.00} m).");
            Expect(peakParticles > 0, $"La chispa suelta partículas (máximo {peakParticles}).");
            Expect(sawImpact, "El gato da un respingo (estado «Impacto»).");
            Expect(lines.Count == 3, $"Timo dice tres líneas la primera vez ({lines.Count}): " + string.Join(" / ", lines.Select(l => l.Length > 40 ? l.Substring(0, 40) + "…" : l)));
            Expect(total >= 5f && total <= 15f, $"Dura {total:0.0} s leyendo a ritmo normal (2,2 s por línea; primera línea a los {firstLine:0.0} s): entre 5 y 15 s.");
            Expect(Notebook.Objective == objectiveBefore, "No cambia el objetivo del cuaderno ni sale ninguno en el HUD.");
            Expect(!machine.IsRunning && !talk.IsRunning, "La interacción termina y devuelve el control.");

            // Segunda vez: una sola línea.
            yield return Focus(machine, ground);
            yield return Press(GamepadButton.South);
            var again = new List<string>();
            yield return Wait(1.6f);
            yield return Read(again);
            yield return Wait(.4f);
            Expect(again.Count == 1, $"La segunda vez Timo dice una sola línea ({again.Count}).");

            // Persistencia: lo consumido sale en el guardado y vuelve con la carga.
            var consumed = new List<string>(); var flagList = new List<string>(); var keys = new List<string>(); var numbers = new List<float>();
            GameState.Export(consumed, flagList, keys, numbers);
            Expect(consumed.Contains(PuebloVivoTimoAparato.SeenFirst), "Lo visto se guarda (evento consumido «" + PuebloVivoTimoAparato.SeenFirst + "»).");
            GameState.Import(new List<string>(), flagList.Where(f => f != "pueblo_vivo.timo.chispa_vista").ToList(), keys, numbers);
            Expect(!GameState.IsConsumed(PuebloVivoTimoAparato.SeenFirst), "Con un guardado sin esa marca vuelve la versión larga (comprobación del mecanismo).");
            GameState.Import(consumed, flagList, keys, numbers);
            Expect(GameState.IsConsumed(PuebloVivoTimoAparato.SeenFirst) && GameState.HasFlag("llegada_plaza"), "Tras cargar vuelve lo consumido y las marcas del recorrido.");

            // ---------- DESPUÉS DEL PLIEGUE ----------
            GameState.SetFlag("pip_desplazado", true);
            yield return Wait(.8f);
            Expect(wheelVerb.gameObject.activeInHierarchy, "Con pip_desplazado aparece la rueda arreglada con su etiqueta.");
            yield return Focus(machine, ground);
            Expect(!Same(Interactor.Current, machine), "El aparato ya no ofrece el verbo de la chispa (en foco: " + Describe(Interactor.Current) + ").");

            yield return Focus(wheelVerb, ground);
            Expect(Same(Interactor.Current, wheelVerb), "El gato ve el verbo de la etiqueta (en foco: " + Describe(Interactor.Current) + ").");
            yield return Photo("despues-01-rueda-con-gato");
            var label = wheelVerb.GetType().GetField("label", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(wheelVerb) as Transform;
            var wheel = wheelVerb.GetType().GetField("wheel", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(wheelVerb) as Transform;
            Quaternion labelRest = label.localRotation, wheelRest = wheel.localRotation;
            float maxLabel = 0f;
            lines.Clear();
            t0 = Time.time; firstLine = -1f; shotSpark = false; shotTalk = false;
            yield return Press(GamepadButton.South);
            guard = 40f; nextPress = float.MaxValue;
            while ((wheelVerb.IsRunning || talk.IsRunning) && guard > 0f)
            {
                maxLabel = Mathf.Max(maxLabel, Quaternion.Angle(labelRest, label.localRotation));
                if (!shotSpark && maxLabel > 6f) { shotSpark = true; yield return Photo("despues-02-etiqueta"); }
                if (talk.IsRunning)
                {
                    if (firstLine < 0f) { firstLine = Time.time - t0; nextPress = Time.time + 2.2f; }
                    string text = talk.CurrentLine != null ? talk.CurrentLine.text : "";
                    if (!string.IsNullOrEmpty(text) && (lines.Count == 0 || lines[lines.Count - 1] != text)) lines.Add(text);
                    if (!shotTalk) { shotTalk = true; yield return Wait(.4f); yield return Photo("despues-03-timo-habla"); }
                    if (Time.time >= nextPress) { yield return Press(GamepadButton.South); nextPress = Time.time + 2.2f; }
                }
                guard -= Time.deltaTime;
                yield return null;
            }
            total = Time.time - t0;
            Expect(maxLabel > 6f, $"La etiqueta se balancea (hasta {maxLabel:0}°).");
            Expect(Quaternion.Angle(wheelRest, wheel.localRotation) > 45f, "La rueda gira un cuarto de vuelta con el perno.");
            Expect(lines.Count == 2 && lines[0].Contains("Lo arreglé yo"), $"Timo dice «Lo arreglé yo… pero ¿para quién?» y una línea más ({lines.Count}).");
            Expect(total >= 5f && total <= 15f, $"Dura {total:0.0} s leyendo a ritmo normal: entre 5 y 15 s.");
            Expect(Notebook.Objective == objectiveBefore, "Tampoco cambia el objetivo después del pliegue.");

            // ---------- C06 ----------
            GameState.SetFlag("nara_rutas_leidas", true);
            yield return Wait(.8f);
            yield return Focus(wheelVerb, ground);
            Expect(!Same(Interactor.Current, wheelVerb), "Con nara_rutas_leidas (C06) el verbo de la rueda se retira (en foco: " + Describe(Interactor.Current) + ").");
            Expect(set.gameObject.activeInHierarchy && machine.gameObject.activeInHierarchy, "El aparato y su hueco siguen en su sitio para C06.01.");
            var stations = FindObjectsByType<SwampStation>(FindObjectsInactive.Include).Where(s => s.name.StartsWith("El encargo del inventor")).ToList();
            Expect(stations.Count >= 1, $"La estación «El encargo del inventor» de C06.01 sigue en la escena ({stations.Count}); a {(stations.Count > 0 ? Vector3.Distance(stations[0].transform.position, machine.InteractionPoint).ToString("0.0") : "–")} m del hueco.");
            yield return Photo("c06-aparato-con-gato");
        }
    }
}
#endif
