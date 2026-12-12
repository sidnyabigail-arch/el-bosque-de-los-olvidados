// Ejecutar con relojero.sh desde Inicio en Play. Se sitúa al gato en el rellano y en la planta baja.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using ElBosque.Interaction;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().path != "Assets/_Project/Scenes/Inicio.unity")
    throw new InvalidOperationException("Arrancar en Inicio, en Play sin pausar.");
if (UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include).Length != 0)
    throw new InvalidOperationException("Ya hay una ranura de partida cargada en esta sesión.");
// El lanzador genera esta copia en una toma privada y conserva allí la semilla y el informe.
const string dir = "__TOMA_RELOJERO__";
if (!Path.IsPathRooted(dir) || !Directory.Exists(dir) || File.Exists(Path.Combine(dir,"guardado.json")))
    throw new InvalidOperationException("Usa tools/campana/relojero.sh con una toma nueva.");
string Seed() => Path.Combine(dir,"semilla.json");
string Slot() => Path.Combine(dir,"guardado.json");
string log = Path.Combine(dir, "recorrido.txt");
var flags = BindingFlags.NonPublic | BindingFlags.Instance;
var fileName = typeof(SaveSystem).GetField("fileName", flags);
var standalone = typeof(SaveSystem).GetField("standaloneFile", flags);
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
if (!db || fileName == null || standalone == null || !File.Exists(Seed())) throw new InvalidOperationException("Faltan la semilla, la base de datos o los campos de ranura.");
Gamepad pad = null;
var muted = new List<InputDevice>();
UnityEngine.Events.UnityAction<Scene, LoadSceneMode> onLoad = null;
Action<PlayModeStateChange> onExit = null;
void Finish()
{
    SceneManager.sceneLoaded -= onLoad;
    EditorApplication.playModeStateChanged -= onExit;
    if (pad != null && pad.added) InputSystem.RemoveDevice(pad);
    foreach (var d in muted) if (d.added) InputSystem.EnableDevice(d);
}
void Record(string line) => File.AppendAllText(log, line + "\n");
IEnumerator Sequence(SaveSystem save)
{
    yield return null;
    var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var inter=cat.GetComponent<Interactor>();
    var village=UnityEngine.Object.FindAnyObjectByType<FloodedVillage>();
    var dial=UnityEngine.Object.FindObjectsByType<FloodedStation>().Single(x=>x.PersistentId=="sumergida.selector");
    var page=UnityEngine.Object.FindObjectsByType<InspectionPoint>().Single(x=>x.PersistentId==FloodedVillage.Date(2));
    if(save.FilePath!=Slot() || village.DateIndex!=2 || !GameState.Reached(FloodedVillage.Side))
        throw new InvalidOperationException("Ranura, accesos o fecha incompatibles");
    IEnumerator Point(Vector3 feet,Vector3 target)
    {
        var forward=Vector3.ProjectOnPlane(target-feet,Vector3.up).normalized;
        cat.Teleport(feet,Quaternion.LookRotation(forward));
        yield return new WaitForSeconds(.45f);
        if(Vector3.Distance(cat.transform.position,feet)>.14f) throw new InvalidOperationException("Los pies no quedaron en la posición de prueba: "+cat.transform.position);
    }
    var upper=new Vector3(65.35f,8.65f,4.02f);
    var lower=new Vector3(65.831f,8.020f,3.399f);
    yield return Point(upper,dial.InteractionPoint);
    if(!object.ReferenceEquals(inter.Current,dial) || inter.CurrentAvailability!=Availability.Ready)
        throw new InvalidOperationException("El dial no recibe foco arriba: "+inter.Current?.Prompt);
    Record("Dial enfocado y listo en el rellano");
    yield return Point(lower,dial.InteractionPoint);
    string reason;
    if(object.ReferenceEquals(inter.Current,dial) || object.ReferenceEquals(inter.Current,page) ||
        dial.GetAvailability(inter,out reason)!=Availability.Hidden) throw new InvalidOperationException("Queda un objetivo del reloj enfocado abajo: "+inter.Current?.Prompt);
    InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.South));
    yield return null; yield return null;
    if(inter.IsActing || village.DateIndex!=2) throw new InvalidOperationException("Se inició un giro desde abajo");
    InputSystem.QueueStateEvent(pad,new GamepadState());
    yield return null;
    Record("Desde la planta baja se pierde el foco y el botón no inicia el giro");
    yield return Point(upper,dial.InteractionPoint);
    if(!object.ReferenceEquals(inter.Current,dial) || inter.CurrentAvailability!=Availability.Ready)
        throw new InvalidOperationException("El selector no se recupera al subir");
    yield return Point(new Vector3(65.80f,8.65f,3.95f),page.InteractionPoint);
    if(!object.ReferenceEquals(inter.Current,page) || inter.CurrentAvailability!=Availability.Ready)
        throw new InvalidOperationException("El documento no recupera el foco en su punto de lectura: "+inter.Current?.Prompt);
    Record("FIN · foco del selector y del documento recuperado en el rellano");
    Finish();
}
IEnumerator Guard(IEnumerator operation)
{
    var stack = new Stack<IEnumerator>();
    stack.Push(operation);
    while (stack.Count > 0)
    {
        object current = null;
        bool more = false;
        try
        {
            more = stack.Peek().MoveNext();
            if (more) current = stack.Peek().Current;
        }
        catch (Exception e)
        {
            while(stack.Count>0)(stack.Pop() as IDisposable)?.Dispose();
            Record("FALLO · " + e);
            Finish();
            yield break;
        }
        if (!more) { stack.Pop(); continue; }
        if (current is IEnumerator nested) stack.Push(nested);
        else yield return current;
    }
}
onExit = state => { if (state == PlayModeStateChange.ExitingPlayMode) { Record("FALLO · Play interrumpido"); Finish(); } };
onLoad = (scene, mode) =>
{
    var saves = UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach (var s in saves) { fileName.SetValue(s,Slot()); standalone.SetValue(s,Slot()); }
    if (scene.name != "AldeaSumergida" || saves.Length != 1 || saves[0].FilePath != Slot())
    {
        Record("FALLO · Escena o ranura inesperada");
        EditorApplication.isPlaying = false;
        return;
    }
    saves[0].StartCoroutine(Guard(Sequence(saves[0])));
};
try
{
    foreach (var d in InputSystem.devices.ToArray())
        if (d.enabled) { muted.Add(d); InputSystem.DisableDevice(d); }
    pad = InputSystem.AddDevice<Gamepad>("Selector del relojero");
    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(Seed(), "AldeaSumergida", db)) throw new InvalidOperationException("No pudo cargarse la semilla");
}
catch { Finish(); throw; }
return dir;
