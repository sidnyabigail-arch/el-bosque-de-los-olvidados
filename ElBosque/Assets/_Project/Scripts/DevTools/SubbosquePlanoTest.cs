#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Regions.Archive;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using Q = ElBosque.Regions.Archive.ArchiveExpedition;

namespace ElBosque.DevTools
{
    /// <summary>
    /// Prueba en Play del plano local del mercado del Subbosque (C11.01): marca de regreso, nota del cuaderno,
    /// panel «subbosque-plano», contexto Menu, gato bloqueado, camino del atajo antes y después de abrirlo,
    /// cierre y reapertura sin duplicar la nota.
    ///
    /// CÓMO SE LANZA (una sola sesión; la lanza Codex, no se ha lanzado nunca):
    ///   1. Entrar en Play con la escena Subbosque cargada desde una partida de PRUEBA (perfil de prueba, no la del
    ///      usuario) que ya tenga la bandera <c>subbosque_descenso_iniciado</c> y NO tenga <c>subbosque.regreso_fijado</c>
    ///      ni <c>subbosque.atajo_abierto</c>; el gato en control (Exploration) y sin cruzar el atajo.
    ///      ArchiveExpedition lee «Started» una vez en Start, así que la bandera debe venir de la partida cargada.
    ///   2. En la consola del Editor: <c>ElBosque.DevTools.SubbosquePlanoTest.Run("/ruta/salida");</c>
    ///      El informe queda en <c>SandboxSelfTest.Report</c> (también en la consola) y en
    ///      <c>/ruta/salida/recorrido.txt</c>, con capturas 01..04 si no es batchmode.
    ///
    /// QUÉ HACE: simula la interacción llamando a <c>Interact(Interactor)</c> de la marca (como <c>ArchiveJourneyTest.Act</c>)
    /// y cierra el plano con el botón de cancelar del mando virtual (Este) la primera vez y con SubbosquePlanoVista.Cerrar() después. No camina hasta la marca.
    ///
    /// PARTIDAS DEL USUARIO: no llama a RequestSave ni a Load. Copia los bytes del archivo de guardado al empezar y
    /// comprueba al terminar que ni el contador de escrituras ni el archivo cambiaron (si cambió, lo restaura).
    /// Restaura en memoria la bandera <c>subbosque.atajo_abierto</c>. NO revierte <c>subbosque.regreso_fijado</c> ni la
    /// nota del lugar: la sesión queda con el regreso fijado, así que repetir la prueba exige reiniciar desde la partida.
    ///
    /// ESTADO: escrita sin compilar ni ejecutar. Depende de la API del contrato C11.01 (SubbosquePlano,
    /// SubbosquePlanoDibujo, SubbosquePlanoVista); hasta que compilen y se ejecute, no demuestra nada.
    /// </summary>
    public sealed class SubbosquePlanoTest : RecorridoConMandoTest
    {
        const string Mark = "subbosque.fijar_regreso", PlaceName = "El pozo y el mercado", PanelName = "subbosque-plano";

        static string folder;
        protected override string Title => "Subbosque · plano local del mercado";
        protected override string OutputFolder => folder;

        public static void Run(string path)
        {
            folder = path;
            Directory.CreateDirectory(path);
            File.WriteAllText(Path.Combine(path, "recorrido.txt"), "");
            Launch<SubbosquePlanoTest>();
        }

        static bool Ready(string id) => Spot(id) && Spot(id).GetAvailability(FindAnyObjectByType<Interactor>(), out _) == Availability.Ready;
        static bool Shown(VisualElement e) => e != null && e.panel != null
            && e.resolvedStyle.display != DisplayStyle.None && e.resolvedStyle.visibility != Visibility.Hidden;
        static int PlaceCount() => Notebook.Places.Count(p => p.Name == PlaceName);
        static string PlaceNote() => Notebook.Places.FirstOrDefault(p => p.Name == PlaceName)?.Note;
        static VisualElement Panel() => FindAnyObjectByType<HudView>()?.Root.Q(PanelName);
        static int Visibles(SubbosquePlano.Tipo tipo) => SubbosquePlano.Caminos.Count(c => c.Tipo == tipo && c.Visible);

        protected override IEnumerator Checks()
        {
            Bind();
            // Guardado del usuario: copia de seguridad en memoria, sin tocar disco.
            var save = FindAnyObjectByType<SaveSystem>();
            string savePath = save ? save.FilePath : null;
            bool hadSave = savePath != null && File.Exists(savePath);
            byte[] savedBytes = hadSave ? File.ReadAllBytes(savePath) : null;
            int writes = save ? save.SavesWritten : 0;

            yield return Body();

            // Limpieza: cerrar el plano si quedó abierto y devolver la bandera del atajo.
            if (SubbosquePlanoVista.Abierta)
            {
                SubbosquePlanoVista.Cerrar();
                yield return WaitFor(() => !SubbosquePlanoVista.Abierta, 2);
            }
            GameState.SetFlag(Q.ShortcutOpen, false);

            // (g) La partida del usuario no se ha tocado.
            if (save)
            {
                bool same = hadSave ? File.Exists(savePath) && File.ReadAllBytes(savePath).SequenceEqual(savedBytes) : !File.Exists(savePath);
                Check(save.SavesWritten == writes && same, "No se escribió ni se cambió ninguna partida durante la prueba");
                if (!same)
                {
                    if (hadSave) File.WriteAllBytes(savePath, savedBytes);
                    else File.Delete(savePath);
                    Log("El archivo de guardado cambió: restaurado desde la copia del inicio");
                }
            }
            else Check(false, "No hay SaveSystem en la escena: no se puede comprobar el guardado del usuario");
        }

        IEnumerator Body()
        {
            // Punto de partida
            bool start = SceneManager.GetActiveScene().name == "Subbosque" && Q.Has(Q.Started)
                && !Q.Has(Q.ReturnMarked) && !Q.Has(Q.ShortcutOpen) && !SubbosquePlanoVista.Abierta
                && Reader.Context == InputContext.Exploration && !Motor.IsLocked;
            if (!Check(start, "Punto de partida: escena Subbosque, descenso iniciado, regreso sin fijar, atajo sin abrir, gato en Exploration"))
                yield break;
            var mark = Spot(Mark);
            yield return WaitFor(() => Ready(Mark), 5);

            var board = Spot(ArchiveStation.BoardId);
            if (!Check(board && Ready(ArchiveStation.BoardId), "El mercado ofrece su tablero en la escena existente")) yield break;
            board.Interact(Interactor);
            yield return WaitFor(() => Panel()?.Q<SubbosquePlanoDibujo>()?.Query<Label>().ToList()
                .Any(l => l.text == "Estás aquí") == true, 3);
            var marketLabels = Panel()?.Q<SubbosquePlanoDibujo>()?.Query<Label>().ToList();
            var marketName = marketLabels?.FirstOrDefault(l => l.text == "Mercado");
            var location = marketLabels?.FirstOrDefault(l => l.text == "Estás aquí");
            Check(marketName != null && location != null && location.parent == marketName.parent,
                  "El tablero indica «Estás aquí» junto al mercado");
            Check(!Q.Has(Q.ReturnMarked) && !Q.Has(Q.ShortcutOpen), "Consultar desde el mercado conserva el progreso del pozo y del atajo");
            SubbosquePlanoVista.Cerrar();
            yield return Frames(2);

            // (a) La marca es visible y está lista tras Started.
            if (!Check(mark && Ready(Mark), "La marca de regreso es visible y está lista tras iniciar el descenso")) yield break;
            Check(!string.IsNullOrWhiteSpace(mark.Prompt), "La marca ofrece un texto de acción antes de fijar el regreso · «" + mark.Prompt + "»");
            Check(Notebook.Places.All(p => p.Name != PlaceName), "La nota «" + PlaceName + "» no existe todavía");
            int places = Notebook.Places.Count;
            yield return Photo("01-marca");

            // (b) Primera interacción.
            mark.Interact(Interactor);
            yield return Frames(3);
            yield return WaitFor(() => SubbosquePlanoVista.Abierta, 2);
            Check(PlaceCount() == 1 && PlaceNote() != null && PlaceNote().StartsWith("Una placa repite el signo de la plaza"),
                  "Aparece la nota del cuaderno «" + PlaceName + "» con su texto");
            Check(Notebook.Places.Count == places + 1, "Solo se añade un lugar al cuaderno");
            Check(Q.Has(Q.ReturnMarked), "Se fija ReturnMarked");
            if (!Check(SubbosquePlanoVista.Abierta, "El plano se abre en la primera interacción")) yield break;
            var panel = Panel();
            Check(Shown(panel), "El panel «" + PanelName + "» está en HudView.Root y se muestra");
            Check(panel != null && panel.Q<SubbosquePlanoDibujo>() != null, "El panel contiene el dibujo del plano");
            var dibujo = panel?.Q<SubbosquePlanoDibujo>();
            yield return WaitFor(() => dibujo != null && dibujo.Query<Label>().ToList().Any(l => l.text == "Estás aquí"), 2);
            var rotulos = dibujo?.Query<Label>().ToList();
            var aqui = rotulos?.Where(l => l.text == "Estás aquí").ToList();
            Check(aqui?.Count == 1, "«Estás aquí» aparece una sola vez en el dibujo");
            if (aqui?.Count == 1)
            {
                var rotuloPozo = rotulos.FirstOrDefault(l => l.text == "Pozo de regreso");
                var rotuloMercado = rotulos.FirstOrDefault(l => l.text == "Mercado");
                Check(rotuloPozo != null && rotuloMercado != null && rotuloMercado.worldBound.center.y < aqui[0].worldBound.center.y &&
                      aqui[0].worldBound.center.y < rotuloPozo.worldBound.center.y,
                      "La marca queda a la altura del pozo: debajo del mercado y encima de «Pozo de regreso»");
            }
            yield return Photo("02-plano-sin-atajo");

            // (c) Contexto y bloqueo.
            Check(Reader.Context == InputContext.Menu, "Con el plano abierto el contexto es Menu · " + Reader.Context);
            Check(Motor.IsLocked, "El gato queda bloqueado con el plano abierto");
            var feet = Motor.transform.position;
            yield return Hold(Vector2.up, .4f);
            Check(Flat(Motor.transform.position - feet).magnitude < .03f, "El stick no mueve al gato con el plano abierto");
            Check(mark.GetAvailability(Interactor, out _) == Availability.Hidden, "La marca no se ofrece de nuevo mientras el plano está abierto");

            // (d) Camino del atajo según la partida.
            Check(!SubbosquePlano.AtajoReconocido && Visibles(SubbosquePlano.Tipo.Atajo) == 0,
                  "Sin ShortcutOpen no hay camino Atajo visible");
            var pozo = SubbosquePlano.Buscar(SubbosquePlano.Pozo);
            var mercado = SubbosquePlano.Buscar(SubbosquePlano.Mercado);
            Check(pozo != null && pozo.Visible && mercado != null && mercado.Visible, "El pozo y el mercado están en el plano desde que se fija el regreso");
            Check(SubbosquePlano.Caminos.Where(c => c.Visible).All(c => SubbosquePlano.Buscar(c.Desde)?.Visible == true
                                                                       && SubbosquePlano.Buscar(c.Hasta)?.Visible == true),
                  "Ningún camino visible une un lugar que la partida aún no descubrió");
            GameState.SetFlag(Q.ShortcutOpen);
            panel?.Q<SubbosquePlanoDibujo>()?.Refrescar();
            yield return Frames(3);
            Check(SubbosquePlano.AtajoReconocido && Visibles(SubbosquePlano.Tipo.Atajo) >= 1, "Con ShortcutOpen hay al menos un camino Atajo visible");
            Check(!SubbosquePlano.AtajoComprobado, "El atajo está reconocido pero aún no comprobado en los dos sentidos");
            Check(SubbosquePlano.Caminos.Where(c => c.Visible).All(c => SubbosquePlano.Buscar(c.Desde)?.Visible == true
                                                                       && SubbosquePlano.Buscar(c.Hasta)?.Visible == true),
                  "Con el atajo abierto tampoco aparece un camino hacia un lugar no descubierto");
            yield return Photo("03-plano-con-atajo");
            GameState.SetFlag(Q.ShortcutOpen, false);

            // (e) Cerrar con cancelar.
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !SubbosquePlanoVista.Abierta, 2);
            Check(!SubbosquePlanoVista.Abierta, "Cancelar con el mando cierra el plano");
            // Cerrar() es la vía de las pruebas largas: con el plano cerrado no hace nada y no falla.
            SubbosquePlanoVista.Cerrar();
            var closed = Panel();
            Check(closed == null || !Shown(closed), "El panel deja de mostrarse al cerrar");
            yield return WaitFor(() => Reader.Context == InputContext.Exploration && !Motor.IsLocked, 2);
            Check(Reader.Context == InputContext.Exploration, "Al cerrar el contexto vuelve a Exploration · " + Reader.Context);
            Check(!Motor.IsLocked, "Al cerrar el gato queda desbloqueado");
            feet = Motor.transform.position;
            yield return Hold(Vector2.up, .4f);
            yield return Hold(Vector2.zero, .1f);
            Check(Flat(Motor.transform.position - feet).magnitude > .05f, "El stick vuelve a mover al gato");
            yield return WaitFor(() => Ready(Mark), 3);
            Check(Ready(Mark) && mark.Prompt == "Consultar el plano del mercado", "La marca vuelve a ofrecerse como «Consultar el plano del mercado»");

            // (f) Segunda interacción: reabre sin duplicar la nota.
            mark.Interact(Interactor);
            yield return Frames(3);
            yield return WaitFor(() => SubbosquePlanoVista.Abierta, 2);
            Check(SubbosquePlanoVista.Abierta && Reader.Context == InputContext.Menu && Motor.IsLocked, "La segunda interacción reabre el plano");
            Check(PlaceCount() == 1 && Notebook.Places.Count == places + 1, "La segunda interacción no duplica la nota del cuaderno");
            yield return Photo("04-reabierto");
            SubbosquePlanoVista.Cerrar();
            yield return WaitFor(() => !SubbosquePlanoVista.Abierta, 2);
            yield return WaitFor(() => Reader.Context == InputContext.Exploration && !Motor.IsLocked, 2);
            Check(!SubbosquePlanoVista.Abierta && Reader.Context == InputContext.Exploration && !Motor.IsLocked,
                  "El segundo cierre también devuelve Exploration y el control del gato");
        }
    }
}
#endif
