#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Regions.Archive;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using Q = ElBosque.Regions.Archive.ArchiveExpedition;

namespace ElBosque.DevTools
{
    public sealed class MercadoConMandoTest : RecorridoConMandoTest
    {
        static string folder;
        protected override string OutputFolder => folder;
        protected override string Title => "Tablero del mercado";
        public static void Run(string path)
        {
            folder = path;
            Launch<MercadoConMandoTest>();
        }

        bool Isolated(SaveSystem save) => save && save.FilePath == Path.Combine(folder, "guardado.json");

        protected override IEnumerator Checks()
        {
            Bind();
            if (!Check(Isolated(FindAnyObjectByType<SaveSystem>()) && SceneManager.GetActiveScene().name == "Valdara"
                && Q.Has("valdara_pozo_estable") && !Q.Has(Q.Started), "La copia histórica está en el pozo estable de Valdara")) yield break;
            yield return Use(Spot(Q.HomeGate));
            if (blocked) yield break;
            yield return WaitFor(() => SceneManager.GetActiveScene().name == "Subbosque", 40);
            if (!Check(SceneManager.GetActiveScene().name == "Subbosque", "Descenso con mando al Subbosque")) yield break;
            yield return Frames(15);
            Bind();
            var save = FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(() => director.CanInspect && !Motor.IsLocked && Spot(ArchiveStation.BoardId), 8);
            if (!Check(Isolated(save) && Q.Has(Q.Started) && !Q.Has(Q.ReturnMarked)
                && !Q.Has(Q.ShortcutOpen), "En el desembarco quedan pendientes la marca y el atajo")) yield break;
            yield return Consultar("subbosque.fijar_regreso", false, "01-pozo");
            if (blocked || !Check(Q.Has(Q.ReturnMarked), "La placa fija el regreso")) yield break;

            float start = metres;
            yield return Route("Del desembarco al mercado", P(-9.52f,-17.07f), P(-7.67f,-15.44f));
            if (blocked) yield break;
            yield return Consultar(ArchiveStation.BoardId, true, "02-tablero");
            if (blocked || !Check(metres - start > 4f && !Q.Has(Q.ShortcutOpen),
                "El gato llegó al tablero con stick y el atajo sigue cerrado")) yield break;
            yield return Photo("03-frente-al-tablero");

            const string label = "Ensayo del tablero del mercado";
            var position = Motor.transform.position;
            int count = save.SavesWritten;
            save.RequestSave(label);
            yield return WaitFor(() => save.SavesWritten > count && !save.SavePending, 8);
            if (!Check(Isolated(save) && save.LastLabel == label && save.SavesWritten > count
                && File.Exists(save.FilePath), "Guardado manual en la ranura aislada frente al tablero")) yield break;
            var oldScene = SceneManager.GetActiveScene().handle;
            if (!Check(save.Load(), "El sistema acepta el archivo recién guardado")) yield break;
            yield return WaitFor(() => SceneManager.GetActiveScene().handle != oldScene, 40);
            if (!Check(SceneManager.GetActiveScene().handle != oldScene && SceneManager.GetActiveScene().name == "Subbosque",
                "Cargar reconstruyó la escena del Subbosque")) yield break;
            yield return Frames(15);
            Bind();
            yield return WaitFor(() => Spot(ArchiveStation.BoardId) && director.CanInspect && !Motor.IsLocked, 8);
            var boards = FindObjectsByType<ArchiveStation>().Count(s => s.PersistentId == ArchiveStation.BoardId);
            if (!Check(Isolated(FindAnyObjectByType<SaveSystem>()) && boards == 1 && Q.Has(Q.ReturnMarked)
                && !Q.Has(Q.ShortcutOpen) && Flat(position - Motor.transform.position).magnitude < .6f,
                "La recarga conserva posición y progreso y monta un solo tablero")) yield break;
            yield return Consultar(ArchiveStation.BoardId, true, "04-tablero-recargado");
            if (!blocked) Check(true, "Recorrido del tablero completado tras guardar y cargar");
        }

        IEnumerator Consultar(string id, bool mercado, string capture)
        {
            yield return Use(Spot(id));
            if (blocked) yield break;
            yield return WaitFor(() => SubbosquePlanoVista.Abierta, 3);
            if (!SubbosquePlanoVista.Abierta) { Stop("El mando no abrió el plano de " + id); yield break; }
            var draw = FindAnyObjectByType<HudView>().Root.Q<SubbosquePlanoDibujo>();
            yield return WaitFor(() => draw != null && draw.Query<Label>().ToList().Any(l => l.text == "Estás aquí"), 3);
            var labels = draw?.Query<Label>().ToList();
            var here = labels?.FirstOrDefault(l => l.text == "Estás aquí");
            var market = labels?.FirstOrDefault(l => l.text == "Mercado");
            var well = labels?.FirstOrDefault(l => l.text == "Pozo de regreso");
            bool located = here != null && market != null && well != null
                && labels.Count(l => l.text == "Estás aquí") == 1
                && (mercado ? here.parent == market.parent : market.worldBound.center.y < here.worldBound.center.y
                    && here.worldBound.center.y < well.worldBound.center.y);
            if (!Check(located && !labels.Any(l => l.text == "Lector" || l.text == "Calle media"),
                "Ubicación verificada con destinos posteriores ocultos · " + id)) { blocked = true; yield break; }
            yield return Photo(capture);
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !SubbosquePlanoVista.Abierta && Reader.IsGameplay && !Motor.IsLocked, 3);
            if (!Check(!SubbosquePlanoVista.Abierta && Reader.IsGameplay && !Motor.IsLocked,
                "Cancelar cierra el plano y devuelve el control")) blocked = true;
        }
    }
}
#endif
