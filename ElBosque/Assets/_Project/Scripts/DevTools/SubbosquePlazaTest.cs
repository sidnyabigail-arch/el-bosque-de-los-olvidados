#if UNITY_EDITOR && BOSQUE_PRUEBAS_PLAZA
using System;
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.Regions.Archive;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using Q = ElBosque.Regions.Archive.ArchiveExpedition;

namespace ElBosque.DevTools
{
    /// <summary>Parte de la plaza de pruebas. Usa su cargador real y el mando del gato en las tres actividades.</summary>
    public sealed class SubbosquePlazaTest : RecorridoConMandoTest
    {
        static string folder;
        protected override string OutputFolder => folder;
        protected override string Title => "TP de Subbosque · tres puntos de campaña";
        public static void Run(string salida)
        {
            folder = salida;
            Directory.CreateDirectory(salida);
            Launch<SubbosquePlazaTest>();
        }

        [Serializable] sealed class EstadoGuardado { public string scene; public string[] flags; }
        protected override IEnumerator Checks()
        {
            Bind();
            if (!Check(PlazaTestRoutes.Active && !PlazaTestRoutes.AwayFromPlaza &&
                SceneManager.GetActiveScene().name == "Valdara", "Inicio en el perfil aislado de Plaza de pruebas")) yield break;

            string[] archivos = {"Subbosque", "Subbosque-Inicio", "Subbosque-Refugio"};
            string[] acciones = {"subbosque.devolver_cinta", "subbosque.fijar_regreso", "subbosque.reparar_entrada"};
            string[] resultados = {Q.Rescued, Q.ReturnMarked, Q.Door};
            for (int i = 0; i < archivos.Length; i++)
            {
                PlazaTestRoutes.Travel(4, i);
                yield return WaitFor(() => SceneManager.GetActiveScene().name == "Subbosque" && FindAnyObjectByType<CatMotor>(), 10);
                if (!Check(SceneManager.GetActiveScene().name == "Subbosque" && PlazaTestRoutes.AwayFromPlaza,
                    archivos[i] + " abrió la escena de expedición")) yield break;
                yield return Frames(4);
                Bind();
                yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked, 6);
                var saves = FindAnyObjectByType<SaveSystem>();
                var plantilla = Path.Combine(Application.dataPath, "../PruebasPlaza/Partidas", archivos[i] + ".json");
                if (!Check(saves && saves.HasSave && File.ReadAllBytes(plantilla).SequenceEqual(File.ReadAllBytes(saves.FilePath)),
                    "El slot de visita contiene " + archivos[i])) yield break;
                var archive = FindAnyObjectByType<Q>();
                var station = Spot(acciones[i]);
                if (!Check(archive && station && station.gameObject.activeInHierarchy && !Q.Has(resultados[i]) &&
                    station.GetAvailability(Interactor, out _) == ElBosque.Interaction.Availability.Ready &&
                    (station.InteractionPoint - Motor.transform.position).magnitude < 3.5f,
                    "Objetivo disponible desde el punto de llegada · " + acciones[i] + " · " + Notebook.Objective)) yield break;
                bool FamiliaVisible() => archive.Child.gameObject.activeInHierarchy && archive.Adult.gameObject.activeInHierarchy;
                if (!Check(FamiliaVisible() == (i == 0), "Actores presentes en la fase correspondiente")) yield break;
                yield return Use(station);
                if (blocked) yield break;
                if (i == 2)
                {
                    if (!Check(Q.Has(Q.LatchRead) && !Q.Has(Q.Door) && !FamiliaVisible(),
                        "Reconocer la cinta deja la hoja cerrada y a la familia dentro")) yield break;
                    var feed = Spot(ElBosque.Regions.Archive.ArchiveStation.FeedId);
                    bool Stored(string flag) => saves.HasSave && JsonUtility.FromJson<EstadoGuardado>(File.ReadAllText(saves.FilePath)).flags.Contains(flag);
                    yield return WaitFor(() => Stored(Q.LatchRead), 4);
                    if (!Check(Stored(Q.LatchRead), "El autoguardado conserva las fibras reconocidas")) yield break;
                    Vector3 start = Motor.transform.position;
                    yield return Use(feed);
                    if (blocked || !Check(Q.Has(Q.FeedRestored) && !Q.Has(Q.Door) &&
                        Vector3.Distance(start, Motor.transform.position) > 1f,
                        "El gato siguió el conducto hasta la llave y restableció la conexión")) yield break;
                    yield return WaitFor(() => Stored(Q.FeedRestored), 4);
                    if (!Check(Stored(Q.FeedRestored) && !Stored(Q.Door), "El avance intermedio guarda la derivación con el refugio cerrado")) yield break;
                    yield return Use(station);
                    if (blocked) yield break;
                }
                if (station.HoldSeconds > 0 && !Q.Has(resultados[i]))
                {
                    // Use comprueba el foco con una pulsación breve. Suéltala antes de la
                    // sujeción definitiva y mantén A hasta el resultado que vería el jugador.
                    yield return HoldState(new GamepadState(), .4f);
                    for (int tick = 0; tick < 18 && !Q.Has(resultados[i]); tick++)
                        yield return HoldState(new GamepadState().WithButton(GamepadButton.South), .2f, false);
                    yield return HoldState(new GamepadState(), .2f);
                    if (!Q.Has(resultados[i]))
                        Log("Cerrojo tras sostener A · foco " + Interactor.Current?.Prompt + " · " +
                            Interactor.CurrentAvailability + " · " + Interactor.BlockedReason +
                            " · distancia " + Vector3.Distance(Motor.transform.position, station.InteractionPoint));
                }
                yield return WaitFor(() => Q.Has(resultados[i]), 4);
                if (!Check(Q.Has(resultados[i]), "La interacción obtuvo " + resultados[i])) yield break;
                if (i == 0 && !Check(Q.Has(Q.RibbonGiven) && !Q.Has(Q.RibbonTied), "Pip se quedó con la cinta")) yield break;
                if (i == 1)
                {
                    if (!Check(SubbosquePlanoVista.Abierta, "La placa abrió el plano del mercado")) yield break;
                    yield return Press(GamepadButton.East);
                    yield return WaitFor(() => !SubbosquePlanoVista.Abierta, 3);
                }
                if (i == 2)
                {
                    yield return WaitFor(() => FamiliaVisible() && !archive.OpeningShelter, 4);
                    if (!Check(FamiliaVisible() && !archive.OpeningShelter, "Pip y Elio aparecen en el refugio tras reparar el cerrojo")) yield break;
                }
                int write = saves.SavesWritten;
                saves.RequestSave("Verificación de " + archivos[i], string.Empty);
                yield return WaitFor(() => saves.SavesWritten > write, 6);
                var data = JsonUtility.FromJson<EstadoGuardado>(File.ReadAllText(saves.FilePath));
                if (!Check(saves.SavesWritten > write && data.scene == "Subbosque" && data.flags.Contains(resultados[i]),
                    "El avance real quedó escrito en el perfil privado")) yield break;
                File.Copy(saves.FilePath, Path.Combine(folder, archivos[i] + "-resultado.json"), true);
                if (i == 2)
                {
                    if (!Check(saves.Load(), "Cargar la apertura guardada desde el perfil privado")) yield break;
                    yield return WaitFor(() => !saves, 12);
                    yield return Frames(8);
                    Bind();
                    archive = FindAnyObjectByType<Q>();
                    var entrance = FindAnyObjectByType<ArchiveShelterFacade>();
                    if (!Check(archive && entrance && Q.Has(Q.Door) && !archive.OpeningShelter && FamiliaVisible() &&
                        Vector3.Distance(archive.Child.position, archive.Adult.position) > .7f &&
                        Vector3.Distance(archive.Child.position, entrance.Threshold) < 1.2f &&
                        entrance.IsOpen, "Al cargar, las hojas siguen abiertas y la familia espera separada en el umbral")) yield break;
                }
                PlazaTestRoutes.ReturnToPlaza();
                yield return WaitFor(() => SceneManager.GetActiveScene().name == "Valdara" && FindAnyObjectByType<CatMotor>(), 10);
                if (!Check(SceneManager.GetActiveScene().name == "Valdara" && !PlazaTestRoutes.AwayFromPlaza,
                    "De vuelta a los puestos para el próximo viaje")) yield break;
                yield return Frames(4);
                Bind();
            }
        }
    }
}
#endif
