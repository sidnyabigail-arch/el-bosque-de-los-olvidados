// C01.05 · Con el turno de Unity reservado, inicia Play en Inicio sin cargar una partida.
// Desde la raíz: unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/cobertizo_c01.cs
// La CLI devuelve el directorio temporal de la toma. En recorrido.txt espera FIN o FALLO y termina Play.
// Se sitúa al gato junto al cobertizo y al porche. Las elecciones, los diálogos y la salida usan un mando virtual.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Dialogue;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using Shed = ElBosque.Mission.ObjetoAusenteCorto;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar en Inicio, en Play sin pausar.");
string repo = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
string source = Path.Combine(repo, "Art/Valdara/jugabilidad/cobertizo/revision-2026-12-12/semilla.json");
var flags = BindingFlags.NonPublic | BindingFlags.Instance;
var fileName = typeof(SaveSystem).GetField("fileName", flags);
var standalone = typeof(SaveSystem).GetField("standaloneFile", flags);
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
if (!db || fileName == null || standalone == null || !File.Exists(source))
    throw new InvalidOperationException("Faltan la semilla, la base de datos o los campos de ranura.");
const string outputDirectory = ""; // El lanzador puede asignar una toma nueva antes de evaluar esta copia.
string dir = Directory.CreateDirectory(string.IsNullOrEmpty(outputDirectory)
    ? Path.Combine(Path.GetTempPath(), "bosque-c01-" + Guid.NewGuid().ToString("N")) : outputDirectory).FullName;
string seed = Path.Combine(dir, "semilla.json");
File.Copy(source,seed);
int branch = 0;
bool reloading = false;
string[] names = { "preguntar", "seguir", "omitir" };
string Slot() => Path.Combine(dir, names[branch] + ".json");
string log = Path.Combine(dir, "recorrido.txt");
const string topic = "Vi un cobertizo deshacerse en el este.";
const string next = "Esta noche solo podrás proteger un lugar. ¿Cuál?\nLleva el fragmento al soporte de bronce junto al pozo.";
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
void Record(string line) => File.AppendAllText(log, names[branch] + " · " + line + "\n");
void Check(bool ok, string msg)
{
    if (!ok) throw new InvalidOperationException(msg);
    Record("OK · " + msg);
}
IEnumerator WaitUntilTrue(Func<bool> predicate, float seconds, string label)
{
    float end = Time.realtimeSinceStartup + seconds;
    while (!predicate() && Time.realtimeSinceStartup < end) yield return null;
    Check(predicate(), label);
}
IEnumerator Input(GamepadState state, int frames = 3)
{
    InputSystem.QueueStateEvent(pad,state);
    for (int i = 0; i < frames; i++) yield return null;
    InputSystem.QueueStateEvent(pad,new GamepadState());
    yield return null;
    yield return null;
}
IEnumerator Film(CatMotor cat, DialogueRunner talk)
{
    var shed = UnityEngine.Object.FindAnyObjectByType<Shed>();
    var film = UnityEngine.Object.FindObjectsByType<Cutscene>().Single(c => c.PersistentId != null && c.PersistentId.EndsWith("corto_objeto_ausente"));
    Check(GameState.HasFlag("prueba_cinta_preservada") && GameState.HasFlag("noche") &&
        GameState.Reached("valdara.fragmento_corteza") && !ElBosque.Resonance.AnchorNetwork.HasChoice &&
        !GameState.HasFlag("brumo_cobertizo") && !GameState.HasFlag(Shed.EvidenceFlag) && !GameState.HasFlag(Shed.PipAskedFlag)
        && !GameState.HasFlag(Shed.PipSkippedFlag) && !film.HasPlayed, "Semilla de la cinta antes del corto");
    var lines = new List<string>();
    void Track()
    {
        if (talk.CurrentLine != null) lines.Add(talk.Speaker + "|" + talk.CurrentLine.text);
    }
    talk.Changed += Track;
    // Puesto de prueba en la calle del propio plano, 4,16 m al suroeste del síntoma.
    Vector3 point = shed.transform.position + new Vector3(-2.4f, 0, -3.4f);
    cat.Teleport(point + Vector3.up * .04f, Quaternion.LookRotation(shed.transform.position-point));
    yield return WaitUntilTrue(() => film.IsPlaying && film.CurrentTime > .65f, 12, "La proximidad activa el corto real");
    if (branch == 2)
    {
        yield return Input(new GamepadState().WithButton(GamepadButton.East));
        yield return WaitUntilTrue(() => film.HasPlayed && !film.IsPlaying, 4, "B omite el corto antes de la pregunta");
    }
    else
    {
        yield return WaitUntilTrue(() => talk.ShowingChoices, 22, "La elección aparece sin confirmar una línea previa");
        Check(!GameState.HasFlag(Shed.EvidenceFlag) && lines.Count == 0 && talk.Selected == 0
            && talk.Choices.Select(c => c.text).SequenceEqual(new[]{"Preguntarle por el cobertizo", "Dejarlo pasar"}),
            "Las dos opciones preceden a la voz de Tú y a la contradicción");
        if (branch == 1)
            yield return Input(new GamepadState {leftStick = Vector2.down}, 2);
        Check(talk.Selected == branch, "El mando enfoca la rama " + names[branch]);
        yield return Input(new GamepadState().WithButton(GamepadButton.South));
        if (branch == 0)
        {
            Check(talk.IsRunning && talk.Speaker == "Tú" && talk.CurrentLine?.text == "¿Viste lo del cobertizo?",
                "La pregunta de Tú aparece tras elegirla");
            yield return Input(new GamepadState().WithButton(GamepadButton.South));
            Check(talk.IsRunning && talk.Speaker == "Pip" && talk.CurrentLine?.text == "¿Qué cobertizo? Ahí nunca hubo nada.",
                "Pip responde a la pregunta");
            yield return Input(new GamepadState().WithButton(GamepadButton.South));
        }
        yield return WaitUntilTrue(() => film.HasPlayed && !film.IsPlaying, 15, "El corto concluye por su salida natural");
    }
    talk.Changed -= Track;
    Check(branch == 0 ? lines.SequenceEqual(new[]{"Tú|¿Viste lo del cobertizo?", "Pip|¿Qué cobertizo? Ahí nunca hubo nada."})
        : lines.Count == 0, "Secuencia de voces observada: " + (lines.Count == 0 ? "silencio" : string.Join(" / ",lines)));
}
void VerifyOutcome()
{
    var notes = Notebook.Places.Where(place => place.Name == "Este de Valdara").ToArray();
    Check(GameState.HasFlag(Shed.EvidenceFlag) && GameState.HasFlag(Shed.PipAskedFlag) == (branch == 0)
        && GameState.HasFlag(Shed.PipSkippedFlag) == (branch == 1), "La elección de Pip corresponde a la rama");
    Check(notes.Length == 1 && notes[0].Note.Contains(branch == 0 ? "Pip dice que nunca existió." : "Pip pasó de largo."),
        "El cuaderno conserva la versión correcta del solar");
}
IEnumerator Brumo(CatMotor cat, DialogueRunner talk)
{
    var interactor = cat.GetComponent<Interactor>();
    var brumo = UnityEngine.Object.FindObjectsByType<Talker>().Single(t => t.Conversation && t.Conversation.name == "Brumo");
    Check(brumo.isActiveAndEnabled && InteractableRegistry.All.Contains(brumo), "Brumo está disponible en el porche");
    for (int i = 0; i < 8 && !object.ReferenceEquals(interactor.Current,brumo); i++)
    {
        var offset = Quaternion.Euler(0,45*i,0)*Vector3.back*.74f;
        var pos = brumo.InteractionPoint + offset;
        pos.y = brumo.transform.position.y + .04f;
        if (!cat.IsSpaceFree(pos)) continue;
        cat.Teleport(pos,Quaternion.LookRotation(-offset));
        for (int frame=0; frame<5; frame++) yield return null;
    }
    Check(object.ReferenceEquals(interactor.Current,brumo) && interactor.CurrentAvailability == Availability.Ready, "El interactor enfoca al carpintero");
    var reader = cat.GetComponent<PlayerInputReader>();
    var director = Camera.main.GetComponent<CameraDirector>();
    var actionField = typeof(PlayerInputReader).GetField("interact",flags);
    var action = actionField?.GetValue(reader) as InputAction;
    Check(action != null,"Se localizó la acción Interact del lector actual");
    bool padBound() => pad.added && pad.enabled && action.enabled && action.controls.Any(c=>c==pad.buttonSouth);
    bool ready() => padBound() && reader.isActiveAndEnabled && interactor.isActiveAndEnabled && !interactor.IsActing
        && reader.Context==InputContext.Exploration && !cat.IsBusy && !cat.IsLocked && director.CanInspect
        && object.ReferenceEquals(interactor.Current,brumo) && interactor.CurrentAvailability==Availability.Ready
        && !pad.buttonSouth.isPressed && !action.IsPressed() && !talk.IsRunning;
    string diagnostics() => $"frame={Time.frameCount}, mando={pad.added}/{pad.enabled}, asignado={padBound()}, A={pad.buttonSouth.isPressed}, Interact={action.phase}, contexto={reader.Context}, cámara={director.Target}/{director.CanInspect}, gato ocupado={cat.IsBusy}, bloqueado={cat.IsLocked}, foco={interactor.Current?.Prompt}/{interactor.CurrentAvailability}, distancia={Vector3.Distance(cat.transform.position,brumo.InteractionPoint):F2}, diálogo={talk.DefaultSpeaker}/{talk.ShowingChoices}";
    InputSystem.QueueStateEvent(pad,new GamepadState());
    int stable = 0;
    float until=Time.realtimeSinceStartup+6;
    while(stable<5 && Time.realtimeSinceStartup<until)
    {
        yield return null;
        stable = ready() ? stable+1 : 0;
    }
    Check(stable==5,"Mando, A libre y foco estables antes de hablar · "+diagnostics());
    bool performed=false;
    IInteractable recipient=null;
    void Performed(InputAction.CallbackContext ctx) { if(ctx.control==pad.buttonSouth) performed=true; }
    void Received(IInteractable target) { recipient=target; }
    action.performed+=Performed;
    interactor.Interacted+=Received;
    try
    {
        InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.South));
        until=Time.realtimeSinceStartup+2;
        while(recipient==null && !talk.IsRunning && Time.realtimeSinceStartup<until) yield return null;
        Check(performed && object.ReferenceEquals(recipient,brumo),"A ejecutó Interact en Brumo · evento="+performed+
            ", receptor="+recipient?.Prompt+" · "+diagnostics());
    }
    finally
    {
        InputSystem.QueueStateEvent(pad,new GamepadState());
        action.performed-=Performed;
        interactor.Interacted-=Received;
    }
    until=Time.realtimeSinceStartup+6;
    while(!(talk.ShowingChoices && talk.DefaultSpeaker=="Brumo") && Time.realtimeSinceStartup<until) yield return null;
    Check(talk.ShowingChoices && talk.DefaultSpeaker=="Brumo","Se abrió el menú del carpintero · "+diagnostics());
    yield return Input(new GamepadState(),3);
    Check(talk.Choices.Count(c => c.text == topic) == 1, "El menú ofrece una sola vez el tema del cobertizo");
    for(int i=0; i<talk.Choices.Count && talk.Choices[talk.Selected].text!=topic; i++)
        yield return Input(new GamepadState {leftStick=Vector2.down},2);
    Check(talk.Choices[talk.Selected].text==topic, "El mando selecciona el relato del cobertizo");
    yield return Input(new GamepadState().WithButton(GamepadButton.South));
    var voices = new List<string>();
    var answer = new List<string>();
    for(int i=0; i<8 && talk.IsRunning && !talk.ShowingChoices; i++)
    {
        voices.Add(talk.Speaker);
        string line=talk.CurrentLine.text;
        if(talk.Speaker=="Brumo") answer.Add(line);
        Record(talk.Speaker+" | "+line);
        yield return Input(new GamepadState().WithButton(GamepadButton.South));
    }
    Check(voices.Count>=2 && voices[0]=="Tú" && voices.Skip(1).All(s=>s=="Brumo") &&
        answer.Any(l=>l.Contains("soporte de bronce") && l.Contains("un ramal")) &&
        answer.Any(l=>l.Contains("campanilla") && l.Contains("amanecer")), "El carpintero explica el límite del soporte");
    Check(talk.ShowingChoices && talk.CanLeave && !talk.Choices.Any(c=>c.text==topic) &&
        GameState.HasFlag("brumo_cobertizo"), "La charla vuelve al menú y consume solo el tema");
    yield return Input(new GamepadState().WithButton(GamepadButton.East));
    yield return WaitUntilTrue(()=>!talk.IsRunning && !cat.IsLocked && cat.GetComponent<PlayerInputReader>().IsGameplay,8,
        "B cierra la charla y devuelve el control");
    yield return WaitUntilTrue(()=>Notebook.Objective==next,5,"El cuaderno dirige al soporte del pozo");
}
IEnumerator Sequence(SaveSystem save)
{
    yield return null;
    yield return null;
    var cat = UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var reader = cat.GetComponent<PlayerInputReader>();
    var director = Camera.main.GetComponent<CameraDirector>();
    var talk = UnityEngine.Object.FindAnyObjectByType<DialogueRunner>();
    yield return WaitUntilTrue(()=>reader.IsGameplay && !cat.IsLocked && director.CanInspect,12,"Control tras la carga");
    if (!reloading)
    {
        yield return Film(cat,talk);
        VerifyOutcome();
        yield return WaitUntilTrue(()=>Notebook.Objective.StartsWith("Habla con Brumo sobre lo que viste.") &&
            reader.Context==InputContext.Exploration && !cat.IsLocked && director.CanInspect,6,"El corto devuelve la exploración y dirige a Brumo");
        var start = cat.transform.position;
        yield return Input(new GamepadState {leftStick=Vector2.down},18);
        Check(Vector3.ProjectOnPlane(cat.transform.position-start,Vector3.up).magnitude>.08f,"El stick mueve al gato después del corto");
    }
    else
    {
        VerifyOutcome();
        var speaker = UnityEngine.Object.FindObjectsByType<Talker>().Single(t=>t.Conversation && t.Conversation.name=="Brumo");
        var choices = speaker.Conversation.Find("menu").choices;
        Check(GameState.HasFlag("brumo_cobertizo") && !choices.Any(c=>c.text==topic && c.Available),
            "El guardado conserva el tema de Brumo ya contado");
        yield return WaitUntilTrue(()=>Notebook.Objective==next,5,"La recarga conserva el objetivo del pozo");
    }
    if(!reloading)
    {
        yield return Brumo(cat,talk);
        int count = save.SavesWritten;
        save.RequestSave("C01.05 · "+names[branch],string.Empty);
        yield return WaitUntilTrue(()=>save.SavesWritten>count && File.Exists(Slot()),10,"Se guarda esta rama");
        reloading=true;
        Check(save.Load(),"Se recarga la misma ranura privada");
    }
    else if(branch+1<names.Length)
    {
        branch++;
        reloading=false;
        Check(SaveSystem.LoadFile(seed,"Valdara",db),"Siguiente rama desde la misma semilla");
    }
    else
    {
        Record("FIN · tres variantes, charla, objetivo y recarga comprobados");
        Finish();
    }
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
            while (stack.Count > 0) (stack.Pop() as IDisposable)?.Dispose();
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
    if (scene.name != "Valdara" || saves.Length != 1 || saves[0].FilePath != Slot())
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
    pad = InputSystem.AddDevice<Gamepad>("Prueba C01.05");
    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(seed, "Valdara", db)) throw new InvalidOperationException("No pudo cargarse la semilla");
}
catch { Finish(); throw; }
return dir;
