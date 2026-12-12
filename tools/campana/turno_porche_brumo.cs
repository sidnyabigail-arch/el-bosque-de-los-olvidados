// Con el turno de Unity reservado, iniciar Play en Inicio y ejecutar desde la raíz del repositorio:
// unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/turno_porche_brumo.cs
// La CLI devuelve la carpeta temporal. En recorrido.txt, esperar FIN o FALLO y terminar Play.
// Ambas entradas proceden de la misma primera partida del jugador Linux R6 del 12-12-2026.
// La primera llega desde la cinta. El ensayo elige la pasarela, usa la cama y genera el guardado del despertar.
// La segunda es el guardado histórico posterior a la escolta y al pliegue. El amanecer se comprueba tras cargarlo.
// Los acercamientos al porche, al soporte y a la cama son situados. Se usan las acciones reales del mando.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Dialogue;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using ElBosque.Interaction;
using ElBosque.Resonance;
using ElBosque.UI;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar en Inicio, en Play sin pausar.");
var events = new List<string>();
var story = new List<string>();
var keys = new List<string>();
GameState.Export(events,story,keys,new List<float>());
if (events.Count+story.Count+keys.Count>0 || UnityEngine.Object.FindAnyObjectByType<ElBosque.DevTools.SandboxSelfTest>())
    throw new InvalidOperationException("Iniciar una sesión nueva de Play sin cargar una partida ni iniciar otro ensayo.");
string repo = Path.GetFullPath(Path.Combine(Application.dataPath,"../.."));
string nightSource = Path.Combine(repo,"Art/Valdara/jugabilidad/cobertizo/revision-2026-12-12/semilla.json");
string dawnSource = Path.Combine(repo,"tools/campana/semillas/primer-amanecer.json");
string dir = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),"bosque-porche-"+Guid.NewGuid().ToString("N"))).FullName;
File.Copy(nightSource,Path.Combine(dir,"tras-cinta-antes-eleccion.json"));
File.Copy(dawnSource,Path.Combine(dir,"primer-amanecer.json"));
int phase = 0;
string Seed() => Path.Combine(dir,phase == 0 ? "tras-cinta-antes-eleccion.json" : "primer-amanecer.json");
string Slot() => Path.Combine(dir, phase == 2 ? "guardado-amanecer.json" : "guardado-noche.json");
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
void Record(string line) => File.AppendAllText(log, phase + " · " + line + "\n");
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
IEnumerator Sequence(SaveSystem save)
{
    yield return null;
    yield return null;
    var cat = UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var reader = cat.GetComponent<PlayerInputReader>();
    var interactor = cat.GetComponent<Interactor>();
    var director = Camera.main.GetComponent<CameraDirector>();
    var talk = UnityEngine.Object.FindAnyObjectByType<DialogueRunner>();
    var residents = UnityEngine.Object.FindObjectsByType<VillageRoutine>(FindObjectsInactive.Include);
    var who = typeof(VillageRoutine).GetField("resident", flags);
    VillageRoutine Resident(VillageRoutine.Resident role) => residents.Single(r => (VillageRoutine.Resident)who.GetValue(r)==role);
    var br = Resident(VillageRoutine.Resident.Brumo);
    var mora = Resident(VillageRoutine.Resident.Mora);
    var elio = Resident(VillageRoutine.Resident.Elio);
    var brumo = br.GetComponentsInChildren<Talker>(true).Single(t=>t.Conversation && t.Conversation.name=="Brumo");
    bool Visible(VillageRoutine person) => person.transform.Find("Visual").gameObject.activeInHierarchy;
    bool Speakers(VillageRoutine person) => person.GetComponentsInChildren<Talker>(true).Any(t=>t.isActiveAndEnabled || InteractableRegistry.All.Contains(t));
    bool Home(VillageRoutine person) => !Visible(person) && !Speakers(person);
    IEnumerator Focus(Interactable target)
    {
        for (int i=0;i<16;i++)
        {
            var offset = Quaternion.Euler(0,45*(i%8),0)*Vector3.back*(i<8?.74f:1f);
            var pos=target.InteractionPoint+offset;
            pos.y=brumo==target ? brumo.transform.position.y+.04f : cat.transform.position.y;
            if (Physics.Raycast(new Vector3(pos.x,target.InteractionPoint.y+.3f,pos.z),Vector3.down,out var hit,2.4f,~0,QueryTriggerInteraction.Ignore))
                pos.y=hit.point.y+.03f;
            if(!cat.IsSpaceFree(pos)) continue;
            cat.Teleport(pos,Quaternion.LookRotation(-offset));
            for(int frame=0;frame<8;frame++)yield return null;
            if(object.ReferenceEquals(interactor.Current,target) && interactor.CurrentAvailability==Availability.Ready) break;
        }
        yield return WaitUntilTrue(()=>object.ReferenceEquals(interactor.Current,target) && interactor.CurrentAvailability==Availability.Ready,
            3,"El foco ofrece "+target.Prompt);
    }
    var pendingRelease=(HashSet<InputAction>)typeof(PlayerInputReader).GetField("waitingRelease",flags).GetValue(reader);
    IEnumerator South(string label,Interactable target,Func<bool> ready,Func<bool> accepted)
    {
        var action=(InputAction)typeof(PlayerInputReader).GetField(target ? "interact" : "confirm",flags).GetValue(reader);
        bool bound() => pad.added && pad.enabled && action.enabled && action.controls.Any(c=>c==pad.buttonSouth);
        bool focus() => !target || (target.isActiveAndEnabled && object.ReferenceEquals(interactor.Current,target)
            && interactor.CurrentAvailability==Availability.Ready && !interactor.IsActing && !cat.IsLocked && !cat.IsBusy && director.CanInspect);
        string detail() => $"frame={Time.frameCount}, mando={pad.added}/{pad.enabled}, ligado={bound()}, A={pad.buttonSouth.isPressed}, {action.name}={action.phase}, esperaSoltar={pendingRelease.Contains(action)}, contexto={reader.Context}, cámara={director.Target}/{director.CanInspect}, gato={cat.IsBusy}/{cat.IsLocked}, foco={interactor.Current?.Prompt}/{interactor.CurrentAvailability}, charla={talk.DefaultSpeaker}/{talk.ShowingChoices}";
        InputSystem.QueueStateEvent(pad,new GamepadState());
        int stable=0;
        float deadline=Time.realtimeSinceStartup+8;
        while(stable<5 && Time.realtimeSinceStartup<deadline)
        {
            yield return null;
            stable=bound() && reader.isActiveAndEnabled && !pendingRelease.Contains(action) && !action.IsPressed() &&
                !pad.buttonSouth.isPressed && focus() && ready() ? stable+1 : 0;
        }
        Check(stable==5,"Preparado "+label+" · "+detail());
        bool performed=false;
        IInteractable recipient=null;
        void Performed(InputAction.CallbackContext ctx){ if(ctx.control==pad.buttonSouth) performed=true; }
        void Received(IInteractable value){recipient=value;}
        action.performed+=Performed;
        interactor.Interacted+=Received;
        try
        {
            InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.South));
            deadline=Time.realtimeSinceStartup+3;
            while(!(performed && (target ? recipient!=null : accepted())) && Time.realtimeSinceStartup<deadline) yield return null;
            Check(performed && (!target || object.ReferenceEquals(recipient,target)),label+" recibió A · evento="+performed+
                ", receptor="+recipient?.Prompt+" · "+detail());
        }
        finally
        {
            InputSystem.QueueStateEvent(pad,new GamepadState());
            action.performed-=Performed;
            interactor.Interacted-=Received;
        }
        deadline=Time.realtimeSinceStartup+5;
        while(!accepted() && Time.realtimeSinceStartup<deadline)yield return null;
        Check(accepted(),label+" produjo el resultado esperado · "+detail());
        yield return Input(new GamepadState(),3);
    }
    IEnumerator Porche()
    {
        var route=(Vector3[])typeof(VillageRoutine).GetField("path",flags).GetValue(br);
        int stop=(int)typeof(VillageRoutine).GetField("storyStop",flags).GetValue(br);
        yield return WaitUntilTrue(()=>Visible(br) && brumo.isActiveAndEnabled && InteractableRegistry.All.Contains(brumo) &&
            Vector3.Distance(br.transform.position,route[stop])<.2f, 10,"Modelo y Talker de Brumo presentes en el porche");
        yield return Focus(brumo);
        var planes=GeometryUtility.CalculateFrustumPlanes(Camera.main);
        Check(br.transform.Find("Visual").GetComponentsInChildren<Renderer>().Any(r=>r.enabled && GeometryUtility.TestPlanesAABB(planes,r.bounds)),
            "El modelo del carpintero entra en el encuadre");
        yield return South("Hablar con Brumo",brumo,()=>reader.Context==InputContext.Exploration && !talk.IsRunning,
            ()=>talk.IsRunning && talk.DefaultSpeaker==brumo.DisplayName);
        for(int i=0;i<12 && talk.IsRunning;i++)yield return Input(new GamepadState().WithButton(talk.CanLeave?GamepadButton.East:GamepadButton.South));
        yield return WaitUntilTrue(()=>!talk.IsRunning && reader.IsGameplay && !cat.IsLocked,8,"El diálogo devuelve el mando");
    }
    yield return WaitUntilTrue(()=>reader.IsGameplay && !cat.IsLocked && director.CanInspect,12,"Exploración disponible");
    Check(save.FilePath==Slot(),"Ranura de la toma aislada");
    if(phase==2)
    {
        Check(GameState.HasFlag("amanecer") && GameState.HasFlag("pip_desplazado") && GameState.HasFlag("ancla/eleccion/valdara.ancla_atajo") && !GameState.HasFlag("brumo_mapa"),"Se cargó el primer amanecer tras el pliegue");
        yield return Porche();
        Check(Visible(mora) && Speakers(mora) && Home(elio),"Mora vuelve a estar disponible y Elio sigue desplazado");
        Record("FIN · turno del porche comprobado");
        Finish();
        yield break;
    }
    if(phase==0)
    {
        Check(GameState.HasFlag("noche") && GameState.HasFlag("prueba_cinta_preservada") && GameState.Reached("valdara.fragmento_corteza") && !AnchorNetwork.HasChoice &&
            !GameState.HasFlag(NightSequence.WakeFlag), "Cinta registrada antes de proteger el ramal");
        yield return Porche();
        Check(Home(mora) && Home(elio),"Mora y Elio ya están en casa al anochecer");
        var station=UnityEngine.Object.FindAnyObjectByType<SoporteDeLaPlaza>();
        var panel=UnityEngine.Object.FindAnyObjectByType<AnchorChoiceView>();
        yield return Focus(station);
        yield return South("Abrir el soporte",station,()=>reader.Context==InputContext.Exploration && !panel.IsOpen,
            ()=>panel.IsOpen && reader.Context==InputContext.Menu);
        var selected=panel.Site;
        Check(selected && selected.PersistentId=="valdara.ancla_atajo" && selected.RequirementsMet && !selected.IsChosen,
            "La pasarela está enfocada y reúne los requisitos");
        yield return South("Confirmar la pasarela",null,()=>panel.IsOpen && panel.Site==selected && reader.Context==InputContext.Menu,
            ()=>selected.IsChosen && AnchorNetwork.HasChoice && !panel.IsOpen);
        yield return WaitUntilTrue(()=>GameState.Reached(selected.PersistentId+".corto") && !Cutscene.AnyPlaying && reader.IsGameplay &&
            !cat.IsLocked,35,"El corto del destino termina antes de volver al porche");
        yield return Porche();
        var bed=UnityEngine.Object.FindObjectsByType<RestPoint>().Single(r=>r.PersistentId=="valdara.cama");
        var night=UnityEngine.Object.FindAnyObjectByType<NightSequence>();
        var sleep=(Cutscene)typeof(NightSequence).GetField("sleepCutscene",flags).GetValue(night);
        Check(sleep && !sleep.HasPlayed && !GameState.HasFlag(NightSequence.WakeFlag),"El corto asociado a la cama está pendiente");
        yield return Focus(bed);
        yield return South("Dormir en la cama",bed,()=>reader.Context==InputContext.Exploration && bed.GetAvailability(interactor,out _)==Availability.Ready,
            ()=>sleep.IsPlaying);
        yield return WaitUntilTrue(()=>sleep.HasPlayed && !sleep.IsPlaying && GameState.HasFlag(NightSequence.WakeFlag) &&
            !Cutscene.AnyPlaying && !cat.IsLocked && reader.IsGameplay,40,"El corto de la cama terminó y despertó Pip");
    }
    Check(!GameState.HasFlag("amanecer") && !GameState.HasFlag(NightSequence.HelpFlag), "Es el despertar antes de responder a Pip");
    yield return WaitUntilTrue(()=>Home(br) && Home(mora) && Home(elio),15,"Al despertar, los tres modelos e interlocutores ya están retirados");
    if(phase==0)
    {
        int writes=save.SavesWritten;
        save.RequestSave("Ensayo privado del despertar de Pip",string.Empty);
        yield return WaitUntilTrue(()=>save.SavesWritten>writes && File.Exists(Slot()),12,"Se conserva el punto intermedio privado del despertar");
        phase=1;
        Check(save.Load(),"Se recarga el despertar generado al dormir");
    }
    else
    {
        phase=2;
        Check(SaveSystem.LoadFile(Seed(),"Valdara",db),"Se abre la copia histórica del primer amanecer");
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
    pad = InputSystem.AddDevice<Gamepad>("Turno en el porche");
    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(Seed(), "Valdara", db)) throw new InvalidOperationException("No pudo cargarse la semilla");
}
catch { Finish(); throw; }
return dir;
