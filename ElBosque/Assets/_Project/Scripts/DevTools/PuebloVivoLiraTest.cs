#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Pueblo vivo, interacción 1 (Lira leyendo en su mesa). Una ejecución dirigida con el mando virtual: antes del pliegue el
    /// gato da un manotazo a la ficha, Lira la atrapa, habla y la devuelve; la segunda vez es una sola línea; con lira_espera se
    /// retira sin tapar su escena principal; después del pliegue la deja aparte y eso sobrevive a guardar y cargar.
    /// Uso, en Play: <c>ElBosque.DevTools.PuebloVivoLiraTest.Run("ruta/de/capturas")</c>; el resultado, en <c>SandboxSelfTest.Report</c>.
    /// La partida de control va a la carpeta de salida, no a la ranura del usuario.
    /// </summary>
    public class PuebloVivoLiraTest : SandboxSelfTest
    {
        static string folder;
        PuebloVivoLiraLectura verb;
        DialogueRunner runner;
        Transform set, card, lira;
        readonly List<string> spoken = new List<string>();

        protected override string Title => "Pueblo vivo · Lira lee en su mesa";

        public static void Run(string output)
        {
            folder = Path.GetFullPath(output);
            Directory.CreateDirectory(folder);
            Launch<PuebloVivoLiraTest>();
        }

        void Bind()
        {
            Rebind();
            verb = FindAnyObjectByType<PuebloVivoLiraLectura>(FindObjectsInactive.Include);
            runner = FindAnyObjectByType<DialogueRunner>();
            set = verb.transform.parent;
            card = set.Find("Ficha corregida");
            lira = set.Find("Lira lectora");
        }

        // Desde el primer momento (y tras cada carga) los guardados de esta prueba van a su carpeta, nunca a la ranura del usuario.
        static void Redirect()
        {
            var serialized = new SerializedObject(FindAnyObjectByType<SaveSystem>());
            serialized.FindProperty("fileName").stringValue = Path.Combine(folder, "partida-lira.json");
            serialized.FindProperty("standaloneFile").stringValue = "";
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }

        // sceneLoaded llega después de los Awake de la escena recargada y antes de sus Start: no queda ningún hueco.
        static void RedirectOnLoad(Scene scene, LoadSceneMode mode) => Redirect();

        IEnumerator Photo(string name)
        {
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, name + ".png"));
            yield return Frames(3);
        }

        Vector3 Floor(Vector3 local) => verb.transform.TransformPoint(local);

        IEnumerator Stand(Vector3 tableLocal, Vector3 lookAtLocal)
        {
            Vector3 feet = Floor(tableLocal);
            feet.y = verb.transform.position.y + .04f;
            Teleport(feet, YawTowards(feet, Floor(lookAtLocal)));
            yield return Wait(.5f);
            yield return WaitFor(() => Reader.IsGameplay, 4f);
            yield return Wait(.35f);
        }

        /// <summary>Lee y avanza las líneas de la conversación en curso; deja lo leído en <see cref="spoken"/>.</summary>
        IEnumerator Converse(string shot)
        {
            spoken.Clear();
            for (int guard = 0; runner.IsRunning && guard < 8; guard++)
            {
                spoken.Add(runner.CurrentLine != null ? runner.CurrentLine.text : "");
                yield return Wait(.55f);
                if (shot != null) yield return Photo($"{shot}-linea{spoken.Count}");
                yield return Press(GamepadButton.South);
                yield return Wait(.15f);
            }
        }

        static bool Near(Transform item, Transform spot) =>
            Vector3.Distance(item.position, spot.position) < .02f && Quaternion.Angle(item.rotation, spot.rotation) < 2f;

        /// <summary>Todas las marcas y eventos de GameState en este momento (para comprobar qué añade una interacción).</summary>
        static HashSet<string> Snapshot()
        {
            var consumed = new List<string>(); var flags = new List<string>();
            GameState.Export(consumed, flags, new List<string>(), new List<float>());
            return new HashSet<string>(consumed.Concat(flags));
        }

        protected override IEnumerator Checks()
        {
            Redirect();
            GameState.TryConsume("bienvenida_valdara");
            foreach (var film in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if (film.PlayWhen == "bienvenida_valdara") film.Resolve();
            Bind();
            yield return Wait(1.0f);
            foreach (var flag in new[] { "pip_desplazado", "lira_espera", PuebloVivoLiraLectura.ApartFlag })
                GameState.SetFlag(flag, false);
            Transform rest = verb.transform.Find("Ficha sobre la mesa");
            Transform apart = verb.transform.Find("Ficha aparte, en el platillo");
            Transform post = verb.transform.parent.parent.Find("Puesto de Lira");
            Expect(verb && card && lira && rest && apart, "La mesa, la ficha y Lira lectora están en la Sala de lectura");
            if (!verb) yield break;
            yield return WaitFor(() => lira.gameObject.activeInHierarchy, 3f);
            Expect(lira.gameObject.activeInHierarchy && !post.Find("Lira").gameObject.activeInHierarchy,
                "Antes de lira_espera: la Lira lectora está, y la Lira del puesto (escena principal de C04.01) aún no");
            Expect(Near(card, rest), "La ficha descansa sobre la mesa");

            // ---------- ANTES DEL PLIEGUE ----------
            yield return Stand(new Vector3(.06f, 0f, -.85f), new Vector3(.06f, 0f, -.27f));
            // La sala sin el montaje, desde la misma posición: la comparación «antes y después».
            set.gameObject.SetActive(false);
            yield return Wait(.3f);
            yield return Photo("00-sala-sin-el-montaje");
            set.gameObject.SetActive(true);
            yield return Wait(.5f);
            Expect(Same(Interactor.Current, verb) && PromptText() == "Dar un manotazo a la ficha",
                   $"El verbo de gato se ofrece de frente a la mesa: {Describe(Interactor.Current)} · indicador «{PromptText()}»");
            yield return Photo("01-antes-ficha-en-la-mesa");
            var flagsBefore = Snapshot();
            float started = Time.time;
            yield return Press(GamepadButton.South);
            yield return Wait(.65f);
            Vector3 flying = card.position;
            Expect(!Near(card, rest) && flying.y > rest.position.y + .05f, $"La ficha sale volando por encima de la mesa (altura +{flying.y - rest.position.y:F2} m)");
            yield return Photo("02-antes-ficha-en-vuelo");
            yield return WaitFor(() => runner.IsRunning, 6f);
            Expect(runner.IsRunning, "Lira empieza a hablar");
            var hand = lira.Find("Ficha en alto");
            Expect(card.parent == hand, "Lira sostiene la ficha mientras habla");
            yield return Wait(.5f);
            Expect(card.position.y > rest.position.y + .03f, $"La sostiene por encima del tablero (+{card.position.y - rest.position.y:F2} m)");
            yield return Converse("03-antes");
            int firstLines = spoken.Count;
            yield return WaitFor(() => !verb.IsRunning, 6f);
            float took = Time.time - started;
            Expect(!verb.IsRunning && Near(card, rest), "Al acabar, la ficha vuelve a su sitio en la mesa");
            Expect(firstLines >= 2 && firstLines <= 3, $"Primera vez: {firstLines} líneas de Lira (2–3)");
            Expect(GameState.IsConsumed(PuebloVivoLiraLectura.SeenBefore) && !GameState.HasFlag(PuebloVivoLiraLectura.ApartFlag),
                   "Antes del pliegue no se aparta nada");
            var added = Snapshot(); added.ExceptWith(flagsBefore);
            Expect(added.All(k => k.StartsWith("pueblo_vivo.lira.") || k.StartsWith("dialogo/Lira_Ambiente/")),
                   "No deja encargo ni objetivo: solo añade marcas propias (" + string.Join(", ", added) + ")");
            Expect(took < 4f + firstLines * 1.2f + 3f, $"Duración total {took:F1} s con {firstLines} pulsaciones (animación ≈ 3 s + lo que se tarde en leer)");
            yield return Photo("04-antes-ficha-devuelta");

            // La segunda vez: una sola línea, otra frase.
            yield return Wait(.6f);
            if (Same(Interactor.Current, verb))
            {
                yield return Press(GamepadButton.South);
                yield return WaitFor(() => runner.IsRunning, 6f);
                yield return Converse(null);
                int again = spoken.Count;
                yield return WaitFor(() => !verb.IsRunning, 6f);
                Expect(again == 1, $"Segunda vez: {again} línea (versión corta)");
            }
            else Expect(false, "El verbo sigue ofreciéndose después de la primera vez");

            // ---------- La charla con la Lira lectora (Talker) desde un lado de la mesa ----------
            yield return Stand(new Vector3(.95f, 0f, .55f), new Vector3(.22f, 0f, .42f));
            Expect(Interactor.Current is Talker t && t.DisplayName == "Lira", $"Desde el costado se ofrece hablar con ella: {Describe(Interactor.Current)}");
            if (Interactor.Current is Talker)
            {
                yield return Press(GamepadButton.South);
                yield return WaitFor(() => runner.IsRunning, 4f);
                yield return Converse("05-charla-antes");
                Expect(spoken.Count == 2, $"Charla de la Lira lectora antes del pliegue: {spoken.Count} líneas");
                yield return Wait(.8f);
            }

            // ---------- Con lira_espera empieza su escena principal: la lectora se retira ----------
            GameState.SetFlag("lira_espera");
            yield return Wait(.4f);
            var mainLira = post.Find("Lira");
            yield return Stand(new Vector3(.06f, 0f, -.85f), new Vector3(.06f, 0f, -.27f));
            Expect(!lira.gameObject.activeInHierarchy && mainLira.gameObject.activeInHierarchy,
                   "Con lira_espera: la Lira lectora se esconde y aparece la del puesto (C04.01 no se tapa)");
            Expect(!Same(Interactor.Current, verb), "Con lira_espera el manotazo deja de ofrecerse");
            yield return Photo("06-lira-espera-escena-principal");
            GameState.SetFlag("lira_espera", false);
            yield return Wait(.4f);

            // ---------- DESPUÉS DEL PLIEGUE ----------
            GameState.SetFlag("pip_desplazado");
            yield return Stand(new Vector3(.06f, 0f, -.85f), new Vector3(.06f, 0f, -.27f));
            Expect(Same(Interactor.Current, verb), $"Después del pliegue el verbo sigue ahí: {Describe(Interactor.Current)}");
            yield return Photo("07-despues-ficha-en-la-mesa");
            // La primera vez después del pliegue: versión larga (dos líneas) tras una pausa en que la mira.
            yield return Press(GamepadButton.South);
            yield return Wait(1.9f);
            Expect(card.parent == hand && !runner.IsRunning, "Después del pliegue Lira mira la ficha un rato antes de decir nada");
            yield return Photo("08-despues-lira-mira-la-ficha");
            yield return WaitFor(() => runner.IsRunning, 6f);
            yield return Converse("09-despues");
            int afterLines = spoken.Count;
            yield return WaitFor(() => !verb.IsRunning, 6f);
            Expect(afterLines == 2 && Near(card, apart), $"La deja aparte, en el platillo ({afterLines} líneas)");
            Expect(GameState.HasFlag(PuebloVivoLiraLectura.ApartFlag), "El cambio queda en una marca guardable");
            yield return Photo("10-despues-ficha-aparte");

            // La charla cambia también (distraída, sin explicar nada).
            yield return Stand(new Vector3(.95f, 0f, .55f), new Vector3(.22f, 0f, .42f));
            if (Interactor.Current is Talker)
            {
                yield return Press(GamepadButton.South);
                yield return WaitFor(() => runner.IsRunning, 4f);
                yield return Converse(null);
                Expect(spoken.Count == 2 && spoken[0].StartsWith("Ah, eres tú"), "Charla de después del pliegue: distinta de la de antes");
            }

            // ---------- Guardar y cargar ----------
            var saves = FindAnyObjectByType<SaveSystem>();
            yield return Stand(new Vector3(.06f, 0f, -.85f), new Vector3(.06f, 0f, -.27f));
            int before = saves.SavesWritten;
            saves.RequestSave("Prueba pueblo vivo Lira");
            yield return WaitFor(() => saves.SavesWritten > before, 4f);
            Expect(saves.SavesWritten > before && File.Exists(Path.Combine(folder, "partida-lira.json")), "La partida de control se guarda (en la carpeta de la prueba)");
            // Se altera el estado para distinguir una restauración de una recarga cualquiera.
            GameState.SetFlag(PuebloVivoLiraLectura.ApartFlag, false);
            yield return Wait(.3f);
            Expect(Near(card, rest), "Alterado el estado, la ficha vuelve a la mesa (control de la prueba)");
            SceneManager.sceneLoaded += RedirectOnLoad;
            bool loaded = saves.Load();
            Expect(loaded, "Se recarga la partida de control");
            if (loaded) yield return Frames(12);
            SceneManager.sceneLoaded -= RedirectOnLoad;
            if (!loaded) yield break;
            Bind();
            yield return Wait(1.2f);
            apart = verb.transform.Find("Ficha aparte, en el platillo");
            Expect(GameState.HasFlag(PuebloVivoLiraLectura.ApartFlag) && Near(card, apart),
                   "Tras cargar, la ficha sigue aparte, en el platillo");
            yield return Stand(new Vector3(.06f, 0f, -.85f), new Vector3(.06f, 0f, -.27f));
            yield return Photo("11-tras-cargar-ficha-aparte");
            yield return WaitFor(() => Same(Interactor.Current, verb), 2f);
            Expect(Same(Interactor.Current, verb), "Tras cargar, el verbo sigue disponible");

            // ---------- Su escena principal con la mesa delante: se ofrece y se ve (al final: sus marcas ya no importan) ----------
            GameState.SetFlag("lira_espera");
            yield return Wait(.4f);
            var principal = verb.transform.parent.parent.Find("Puesto de Lira/Lira");
            Vector3 ante = principal.position + principal.forward * .75f;
            ante.y = verb.transform.position.y + .04f;
            Teleport(ante, YawTowards(ante, principal.position));
            yield return Wait(1.0f);
            Expect(Interactor.Current is Talker m && m.DisplayName == "Lira", $"La Lira de su escena principal se ofrece: {Describe(Interactor.Current)}");
            yield return Photo("12-escena-principal-de-pie");
            if (Interactor.Current is Talker)
            {
                yield return Press(GamepadButton.South);
                yield return WaitFor(() => runner.IsRunning, 6f);
                yield return Wait(1.0f);
                yield return Photo("13-escena-principal-habla");
            }
        }
    }
}
#endif
