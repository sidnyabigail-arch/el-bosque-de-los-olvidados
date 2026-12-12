// C11 · Recorrido con mando desde el pozo estable de Valdara hasta el tablero del mercado.
// Reservar el turno de Unity y arrancar una sesión nueva de Play desde Inicio, sin pausar y con avance de fotogramas.
// Desde la raíz: unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/mercado_subbosque.cs
// La CLI devuelve la carpeta privada. Leer recorrido.txt hasta FALLO o «Recorrido del tablero completado tras guardar y cargar».
// Salir de Play antes de otra prueba. Quedan cuatro capturas y guardado.json para repetir la consulta.
using System;
using System.IO;
using System.Reflection;
using ElBosque.Core;
using ElBosque.DevTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar en Inicio en una sesión nueva de Play sin pausar.");
var source = Path.GetFullPath(Path.Combine(Application.dataPath,
    "../../Art/Valdara/jugabilidad/regreso/revision-2026-12-11/campana-pozo-0016/plaza/ultima-partida.json"));
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
var flags = BindingFlags.Instance | BindingFlags.NonPublic;
var campaign = typeof(SaveSystem).GetField("fileName", flags);
var standalone = typeof(SaveSystem).GetField("standaloneFile", flags);
if (!File.Exists(source) || !db || campaign == null || standalone == null)
    throw new InvalidOperationException("Faltan la semilla histórica, la base de datos o los campos de ranura.");
string run = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "bosque-mercado-subbosque-" + Guid.NewGuid().ToString("N"))).FullName;
string seed = Path.Combine(run, "pozo.json");
string slot = Path.Combine(run, "guardado.json");
File.Copy(source, seed);

var original = InputSystem.settings;
var settings = UnityEngine.Object.Instantiate(original);
settings.hideFlags = HideFlags.HideAndDontSave;
settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
bool started = false;
UnityEngine.Events.UnityAction<Scene, LoadSceneMode> onLoad = null;
Action<PlayModeStateChange> onExit = null;
void Finish()
{
    SceneManager.sceneLoaded -= onLoad;
    EditorApplication.playModeStateChanged -= onExit;
    InputSystem.settings = original;
    UnityEngine.Object.Destroy(settings);
}
onExit = state => { if (state == PlayModeStateChange.ExitingPlayMode) Finish(); };
onLoad = (scene, mode) =>
{
    var saves = UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach (var save in saves)
    {
        campaign.SetValue(save, slot);
        standalone.SetValue(save, slot);
    }
    if (saves.Length != 1 || saves[0].FilePath != slot || scene.name != (started ? "Subbosque" : "Valdara"))
    {
        File.AppendAllText(Path.Combine(run, "recorrido.txt"), "FALLO · Escena o ranura inesperada al cargar " + scene.name + "\n");
        EditorApplication.isPlaying = false;
        return;
    }
    if (!started)
    {
        started = true;
        MercadoConMandoTest.Run(run);
    }
};
try
{
    InputSystem.settings = settings;
    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(seed, "Valdara", db)) throw new InvalidOperationException("La copia del pozo no se pudo cargar.");
}
catch { Finish(); throw; }
return run;
