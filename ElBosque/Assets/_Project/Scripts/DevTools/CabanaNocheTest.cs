#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Lighting;
using ElBosque.Mission;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>
    /// C02.01–C02.02 fotografiado entero: Brumo (campanilla, cobertizo y caja), el farol que Pip cuelga, la cinta en la caja de
    /// testigos y los motivos de la cama. Los dos cortos corren enteros a paso fijo (1/30 s), así que cada captura corresponde a
    /// un instante exacto del corto; además mide cuánto salta el farol al pasar del gancho a la mano de Pip y vuelta, y la
    /// atenuación de las luces mientras dura la escolta. Usar el cerrojo y respaldar la partida antes de lanzarla.
    /// </summary>
    public class CabanaNocheTest : SandboxSelfTest
    {
        static string folder;
        DialogueRunner dialogue;

        protected override string Title => "Cabaña y primera noche";

        public static void Run(string output)
        {
            Launch<CabanaNocheTest>();
            folder = output;
            Directory.CreateDirectory(output);
        }

        void Note(string text) => File.AppendAllText(Path.Combine(folder, "medidas.txt"), text + "\n");

        IEnumerator Capture(string name)
        {
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, name + ".png"));
            yield return Frames(2);
        }

        static Vector3 Center(Transform t)
        {
            var renderers = t.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0) return t.position;
            Bounds bounds = renderers[0].bounds;
            foreach (var r in renderers) bounds.Encapsulate(r.bounds);
            return bounds.center;
        }

        IEnumerator Near(IInteractable target)
        {
            Vector3 p = target.InteractionPoint;
            Teleport(new Vector3(p.x, 0f, p.z - 0.74f), 0f);
            yield return Wait(1.2f);
        }

        IEnumerator FocusWithPad(IInteractable target)
        {
            for (int i = 0; i < 55 && !Same(Interactor.Current, target); i++)
            {
                Vector3 delta = Vector3.ProjectOnPlane(target.InteractionPoint - Motor.transform.position, Vector3.up);
                yield return Hold(StickFor(delta) * .75f, .075f, false, false);
            }
            yield return Hold(Vector2.zero, .12f);
            Expect(Same(Interactor.Current, target), $"El mando enfoca «{target.Prompt}» (actual {Describe(Interactor.Current)}).");
        }

        /// <summary>Avanza las líneas hasta que aparezca el menú o acabe la conversación, fotografiando cada línea nueva.</summary>
        IEnumerator Lines(string tag)
        {
            DialogueLine seen = null;
            int line = 0;
            for (int i = 0; i < 40 && dialogue.IsRunning && !dialogue.ShowingChoices; i++)
            {
                yield return Wait(.45f);
                if (!dialogue.IsRunning || dialogue.ShowingChoices) break;
                if (tag != null && dialogue.CurrentLine != seen)
                {
                    seen = dialogue.CurrentLine;
                    Note($"{tag} · {dialogue.Speaker}: {seen.text}");
                    yield return Wait(.6f);
                    yield return Capture($"{tag}-{++line:00}");
                }
                yield return Press(GamepadButton.South);
            }
        }

        IEnumerator Topic(string target, string tag)
        {
            if (!dialogue.ShowingChoices) { Expect(false, $"Sin menú al pedir «{target}»"); yield break; }
            for (int i = 0; i < dialogue.Choices.Count && dialogue.Choices[dialogue.Selected].target != target; i++)
                yield return Hold(Vector2.down, .08f);
            bool found = dialogue.Choices[dialogue.Selected].target == target;
            Expect(found, $"El menú de Brumo ofrece «{target}»");
            if (!found) yield break;
            yield return Press(GamepadButton.South);
            yield return Wait(.3f);
            yield return Lines(tag);
        }

        IEnumerator CloseTalk()
        {
            yield return Lines(null);
            if (dialogue.ShowingChoices) yield return Press(GamepadButton.East);
            yield return Wait(.85f);
        }

        void Menu(string moment)
        {
            if (dialogue.ShowingChoices)
                Note($"menú ({moment}): " + string.Join(" | ", dialogue.Choices.Select(c => c.text)));
        }

        /// <summary>
        /// Deja correr un corto entero: una captura cada <paramref name="step"/> segundos del corto, otras en los instantes
        /// pedidos y una por línea de conversación. <paramref name="frame"/> se llama en cada fotograma del corto.
        /// </summary>
        IEnumerator Film(Cutscene film, string tag, float step, float[] extra, System.Action<float> frame)
        {
            yield return WaitFor(() => film.IsPlaying, 14f);
            Expect(film.IsPlaying, tag + ": el corto empieza");
            if (!film.IsPlaying) yield break;
            DialogueLine seen = null;
            var pending = new Queue<float>(extra ?? new float[0]);
            float next = 0f, limit = Time.realtimeSinceStartup + 150f;
            int line = 0;
            Time.captureDeltaTime = 1f / 30f;
            while (film.IsPlaying && Time.realtimeSinceStartup < limit)
            {
                if (dialogue.IsRunning)
                {
                    yield return Wait(.5f);
                    if (dialogue.IsRunning && dialogue.CurrentLine != seen)
                    {
                        seen = dialogue.CurrentLine;
                        yield return Wait(.7f);
                        Note($"{tag} t={film.CurrentTime:F2} · {dialogue.Speaker}: {seen.text}");
                        yield return Capture($"{tag}-linea{++line:00}");
                    }
                    if (dialogue.IsRunning) yield return Press(GamepadButton.South);
                    continue;
                }
                float t = film.CurrentTime;
                frame?.Invoke(t);
                bool due = t >= next;
                if (pending.Count > 0 && t >= pending.Peek()) { due = true; pending.Dequeue(); }
                if (due)
                {
                    next = (Mathf.Floor(t / step) + 1f) * step;
                    yield return Capture($"{tag}-t{Mathf.RoundToInt(t * 100f):0000}");
                }
                else yield return null;
            }
            Time.captureDeltaTime = 0f;
            Expect(!film.IsPlaying, tag + ": el corto acaba");
        }

        protected override IEnumerator Checks()
        {
            dialogue = FindAnyObjectByType<DialogueRunner>();
            Transform world = GameObject.Find("Mundo").transform;
            var films = FindObjectsByType<Cutscene>(FindObjectsInactive.Include);
            Cutscene lanternFilm = films.First(c => c.PersistentId == "valdara.corto_farol");
            Cutscene boxFilm = films.First(c => c.PersistentId == "valdara.corto_caja_testigos");

            FindObjectsByType<Pickup>(FindObjectsInactive.Include).First(p => p.PersistentId == "valdara.fragmento_corteza")
                .Interact(Interactor);
            GameState.TryConsume("bienvenida_valdara");
            foreach (var film in films)
                if (film.PlayWhen == "bienvenida_valdara") film.Resolve();

            var bed = FindAnyObjectByType<RestPoint>();
            yield return Frames(5);
            var brumo = FindObjectsByType<Talker>().First(t => t.DisplayName == "Brumo");
            yield return Near(brumo);
            GameState.SetFlag("llegada_plaza");
            Teleport(new Vector3(-28f, 0f, -0.5f), 0f);
            yield return WaitFor(() => !brumo.GetComponent<VillageRoutine>().CallingBrumo, 30f);
            yield return Wait(2f);
            yield return Near(brumo);
            brumo.Interact(Interactor);
            yield return Wait(.6f);
            yield return Lines("brumo-llegada");
            Menu("primera charla");
            yield return CloseTalk();

            var box = FindAnyObjectByType<WitnessBox>();
            Vector3 byBed = box.transform.position;
            // La caja todavía está dentro y el gato no conoce el regalo de Pip.
            GameState.SetFlag("contradiccion_objeto_este");
            brumo.Interact(Interactor);
            yield return Wait(.6f);
            yield return Lines(null);
            Menu("segunda charla");
            yield return Capture("brumo-menu");
            yield return Topic("cobertizo", "brumo-cobertizo");
            yield return Topic("campanilla", "brumo-campanilla");
            Expect(dialogue.ShowingChoices && !dialogue.Choices.Any(c => c.target == "caja" || c.target == "caja_guardada"),
                "Brumo no ofrece la caja antes de tener la cinta");
            yield return Topic("dormir_sin_cinta", "brumo-cama");
            Menu("tras las tres preguntas");
            yield return CloseTalk();

            var hook = FindObjectsByType<RepairSpot>(FindObjectsInactive.Include).First(s => s.PersistentId == "valdara.gancho_farol");
            yield return WaitFor(() => hook.gameObject.activeInHierarchy && hook.GetAvailability(Interactor, out _) == Availability.Ready, 80f);
            Expect(hook.gameObject.activeInHierarchy, "El gancho espera el farol");

            // El farol: el del gancho y el que baja a los brazos de Pip. En cada fotograma tiene que verse uno y solo uno,
            // y el relevo y el recorrido no pueden dar saltos.
            Transform pip = world.Find("Plaza/Pip (tarde)");
            Transform hookLamp = world.Find("Gancho del farol/Farol colgado/Farol de gancho");
            Transform carried = world.Find("Gancho del farol/Farol colgado/Farol en brazos de Pip");
            Expect(hookLamp != null && carried != null, "Existen el farol del gancho y el suelto que baja a los brazos de Pip");
            bool inArms = false, seeded = false;
            Vector3 last = Vector3.zero;
            float biggest = 0f, lowest = float.MaxValue;
            int wrong = 0;
            System.Action<float> follow = t =>
            {
                if (hookLamp == null || carried == null) return;
                bool arms = carried.gameObject.activeInHierarchy;
                if (arms == hookLamp.gameObject.activeInHierarchy) { wrong++; return; }
                Vector3 c = Center(arms ? carried : hookLamp);
                if (seeded)
                {
                    float jump = Vector3.Distance(last, c);
                    biggest = Mathf.Max(biggest, jump);
                    if (arms != inArms)
                        Note($"farol: pasa {(arms ? "del gancho a los brazos" : "de los brazos al gancho")} en t={t:F2}; salto " +
                             $"{jump:F3} m (antes {last.ToString("F2")}, después {c.ToString("F2")}; Pip {pip.position.ToString("F2")})");
                }
                if (arms && c.y < lowest) lowest = c.y;
                inArms = arms;
                last = c;
                seeded = true;
            };
            yield return Near(hook);
            hook.Interact(Interactor);
            yield return Film(lanternFilm, "farol", .3f, new[] { 1.0f, 1.1f, 1.7f, 2.3f, 2.45f }, follow);
            Note($"farol: mayor salto entre fotogramas {biggest:F3} m; altura mínima en brazos {lowest:F2}; Pip en y={pip.position.y:F2}; fotogramas con dos o ninguno: {wrong}");
            Expect(wrong == 0 && biggest < .15f, "El farol no se duplica, no desaparece ni salta");
            yield return Wait(.8f);
            yield return Capture("farol-despues");

            bool blocked = bed.GetAvailability(Interactor, out string why) == Availability.Blocked;
            Note("cama antes de registrar: " + why);
            Expect(blocked && why.Contains("cinta de Pip"), "La cama pide la cinta con motivo de Brumo");

            // La caja de testigos.
            Expect(Vector3.Distance(byBed, box.transform.position) > 1f, "La caja sale al porche");
            yield return Near(brumo);
            brumo.Interact(Interactor);
            yield return Wait(.6f);
            yield return Lines(null);
            yield return Topic("caja", "brumo-caja");
            yield return CloseTalk();
            yield return Near(box);
            yield return FocusWithPad(box);
            Transform shine = box.transform.Find("Brillo de la caja");
            Expect(shine != null && shine.gameObject.activeInHierarchy, "La caja brilla mientras la cinta espera");
            yield return Capture("caja-antes");
            Note("objetivo antes de la caja: " + Notebook.Objective);
            yield return Press(GamepadButton.South);
            // La cinta que Brumo mira a la luz tiene que estar en su mano, no flotando: distancia mientras se ve.
            Transform brumoHand = world.Find("Brumo").GetComponentsInChildren<Transform>(true).First(x => x.name == "RightHand");
            Transform ribbon = world.Find("Cinta a la luz");
            float farthest = -1f;
            System.Action<float> held = t =>
            {
                if (ribbon == null || !ribbon.gameObject.activeInHierarchy || t < 1.5f || t > 3.2f) return;
                float gap = Vector3.Distance(brumoHand.position, ribbon.position);
                if (gap <= farthest) return;
                farthest = gap;
                Note($"cinta a la luz: t={t:F2} mano {brumoHand.position.ToString("F2")} cinta {ribbon.position.ToString("F2")} " +
                     $"separación {gap:F3} m");
            };
            yield return Film(boxFilm, "caja", .35f, null, held);
            Expect(farthest >= 0f && farthest < .16f, "Brumo sostiene la cinta en la mano");
            yield return Wait(.8f);
            yield return Capture("caja-despues");
            Expect(box.IsRegistered && GameState.HasFlag("prueba_cinta_preservada"), "La cinta queda registrada");
            Expect(Vector3.Distance(byBed, box.transform.position) < .04f, "Brumo devuelve la caja junto a la cama");
            Transform witness = box.transform;
            var open = witness.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Tapa abierta");
            var inside = witness.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Interior de la caja");
            Expect(open != null && !open.gameObject.activeInHierarchy && inside != null && !inside.gameObject.activeInHierarchy,
                "La caja queda cerrada al terminar");
            Expect(shine != null && !shine.gameObject.activeInHierarchy, "El brillo de la caja se apaga al registrar");
            Note("objetivo tras la caja: " + Notebook.Objective);
            blocked = bed.GetAvailability(Interactor, out why) == Availability.Blocked;
            Note("cama tras registrar: " + why);
            Expect(blocked && why.Contains("elige qué lugar proteger"), "La cama pide elegir qué proteger, no volver a registrar");
            yield return Near(brumo);
            brumo.Interact(Interactor);
            yield return Wait(.6f);
            yield return Lines(null);
            Menu("tras registrar");
            yield return Topic("caja_guardada", "brumo-guardada");
            yield return CloseTalk();

            yield return Escort();
        }

        /// <summary>La atenuación de la escolta, con sus dos hitos puestos a mano: baja a 0,38 y vuelve a 1.</summary>
        IEnumerator Escort()
        {
            var regional = FindAnyObjectByType<LuzRegional>();
            var field = typeof(LuzRegional).GetField("factorEscolta", BindingFlags.NonPublic | BindingFlags.Instance);
            Expect(regional != null && field != null, "Hay luz regional con factor de escolta");
            if (regional == null || field == null) yield break;
            float Sum() => FindObjectsByType<Light>().Where(l => l.isActiveAndEnabled && l.type != LightType.Directional).Sum(l => l.intensity);
            Teleport(new Vector3(-27f, 0f, .4f), 0f);
            yield return Wait(2.5f);
            float before = (float)field.GetValue(regional), sumBefore = Sum();
            yield return Capture("escolta-1-antes");
            GameState.SetFlag("pip_llamada_atendida");
            yield return Wait(2.5f);
            float during = (float)field.GetValue(regional), sumDuring = Sum();
            yield return Capture("escolta-2-atenuada");
            GameState.SetFlag("pip_en_puerta");
            yield return Wait(2.5f);
            float after = (float)field.GetValue(regional), sumAfter = Sum();
            yield return Capture("escolta-3-restaurada");
            Note($"escolta: factor {before:F2} → {during:F2} → {after:F2}; suma de luces puntuales {sumBefore:F1} → {sumDuring:F1} → {sumAfter:F1}");
            Expect(Mathf.Abs(before - 1f) < .01f && Mathf.Abs(during - .38f) < .02f && Mathf.Abs(after - 1f) < .01f,
                "La atenuación baja a 0,38 entre los dos hitos y vuelve a 1");
        }
    }
}
#endif
