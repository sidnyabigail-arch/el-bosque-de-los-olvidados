// Con turno reservado, iniciar Play en Inicio sin pausar. Desde la raíz del repositorio:
// unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/borde_pantano.cs
// En la carpeta devuelta por la CLI, consultar recorrido.txt y final.png antes de salir de Play.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar desde Inicio en Play sin pausar.");
string source=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/PantanoOlvido/jugabilidad/revision-2026-12-12/caida-coro/lector-y-aguja.json"));
if(!File.Exists(source)) throw new FileNotFoundException("Falta el guardado histórico del lector.",source);
string dir=Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),"bosque-borde-pantano-"+Guid.NewGuid().ToString("N"))).FullName;
File.Copy(source,Path.Combine(dir,"entrada.json"));
string slot = Path.Combine(dir,"guardado.json");
string seed = Path.Combine(dir,"entrada.json");
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
var binding = BindingFlags.Instance | BindingFlags.NonPublic;
var campaign = typeof(SaveSystem).GetField("fileName",binding);
var standalone = typeof(SaveSystem).GetField("standaloneFile",binding);
if (!db || campaign == null || standalone == null || !File.Exists(seed)) throw new InvalidOperationException("Faltan semilla, base de datos o campos de ranura.");
var original = InputSystem.settings;
var settings = UnityEngine.Object.Instantiate(original);
settings.hideFlags = HideFlags.HideAndDontSave;
settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
Gamepad pad = null;
var muted = new List<InputDevice>();
void Log(string line) => File.AppendAllText(Path.Combine(dir,"recorrido.txt"),line+"\n");
UnityEngine.Events.UnityAction<Scene,LoadSceneMode> load = null;
Action<PlayModeStateChange> exit = null;
void Finish()
{
    SceneManager.sceneLoaded -= load;
    EditorApplication.playModeStateChanged -= exit;
    if (pad != null && pad.added) InputSystem.RemoveDevice(pad);
    foreach (var device in muted) if (device.added) InputSystem.EnableDevice(device);
    InputSystem.settings = original;
    UnityEngine.Object.Destroy(settings);
}
IEnumerator Test()
{
    yield return null;
    var cat = UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var reader = cat.GetComponent<PlayerInputReader>();
    var cc = cat.GetComponent<CharacterController>();
    float deadline = Time.realtimeSinceStartup + 10f;
    while ((!reader.IsGameplay || cat.IsLocked) && Time.realtimeSinceStartup < deadline) yield return null;
    if (!reader.IsGameplay || cat.IsLocked) throw new Exception("Exploración sin control en la semilla.");
    var start=new Vector3(-2.95f,.91f,20.4f);
    var gap=new Vector3(-2.52f,.91f,19.86f);
    var end=new Vector3(-2.07f,.91f,19.22f);
    var fence=new Vector3(-2.334f-(-2.729f),0,20.073f-19.688f).normalized;
    var normal=new Vector3(fence.z,0,-fence.x);
    float Side(Vector3 pos)=>Vector3.Dot(pos-gap,normal);
    bool External(RaycastHit hit)=>!hit.collider.transform.IsChildOf(cat.transform);
    RaycastHit Floor(Vector3 p)=>Physics.RaycastAll(p+Vector3.up*.18f,Vector3.down,.55f,~0,QueryTriggerInteraction.Ignore)
        .Where(h=>External(h)&&h.normal.y>.65f).OrderBy(h=>h.distance).FirstOrDefault();
    var floor=Floor(start);
    if(!floor.collider || Mathf.Abs(floor.point.y-.888f)>.08f) throw new Exception("Falta el suelo del origen de la terraza.");
    var forward=Vector3.ProjectOnPlane(gap-start,Vector3.up).normalized;
    cat.Teleport(floor.point+Vector3.up*.025f,Quaternion.LookRotation(forward));
    for(int i=0;i<4;i++)yield return null;
    var pos=cat.transform.position;
    var previous=pos;
    string failure="";
    float startSide=Side(pos),maxSide=startSide,lastLog=-1f;
    float contactTime=0f,nearestBarrier=999f;
    string barrierName="";
    float until=Time.realtimeSinceStartup+8f;
    Log("Inicio "+pos.ToString("F3")+" rumbo a "+gap.ToString("F3")+" y "+end.ToString("F3")+" lado firmado="+startSide.ToString("F3"));
    while(Time.realtimeSinceStartup<until && contactTime<.85f && failure=="")
    {
        var heading=Vector3.ProjectOnPlane((Side(pos)<-.32f?gap:end)-pos,Vector3.up).normalized;
        var stick=new Vector2(Vector3.Dot(heading,cat.WorldDirection(Vector2.right)),Vector3.Dot(heading,cat.WorldDirection(Vector2.up))).normalized;
        InputSystem.QueueStateEvent(pad,new GamepadState{leftStick=stick*.85f});
        yield return null;
        pos=cat.transform.position;
        var moved=pos-previous;
        previous=pos;
        var support=Floor(pos);
        float side=Side(pos);
        maxSide=Mathf.Max(maxSide,side);
        var hit=Physics.SphereCastAll(pos+Vector3.up*(cc.stepOffset+.12f),cc.radius*.65f,heading,.55f,~0,QueryTriggerInteraction.Ignore)
            .Where(h=>External(h)&&Vector3.Dot(h.normal,heading)<-.35f).OrderBy(h=>h.distance).FirstOrDefault();
        bool nearGap=Mathf.Abs(Vector3.Dot(pos-gap,fence))<.41f && side>-.58f;
        bool blocked=nearGap && hit.collider && hit.distance<.19f && Vector3.Dot(moved,normal)<.02f;
        contactTime=blocked?contactTime+Time.deltaTime:0;
        if(hit.collider&&nearGap){barrierName=hit.collider.name;nearestBarrier=Mathf.Min(nearestBarrier,hit.distance);}
        if(Time.time-lastLog>.12f){Log("pos="+pos.ToString("F3")+" lado="+side.ToString("F3")+" piso="+(support.collider?support.collider.name:"ninguno")
            +" barrera="+(hit.collider?hit.collider.name:"ninguna")+" distancia="+hit.distance.ToString("F3")+" contacto="+contactTime.ToString("F2"));lastLog=Time.time;}
        if(!support.collider || pos.y<.69f || side>.04f || moved.magnitude>.38f || Vector3.Dot(moved,normal)<-.18f || !reader.IsGameplay)
            failure="El gato cruzó la línea, cayó, perdió el control o fue recolocado.";
    }
    InputSystem.QueueStateEvent(pad,new GamepadState());
    if(failure=="" && (contactTime<.85f || maxSide-startSide<.18f)) failure="No se demostró un bloqueo continuo en el hueco con avance previo.";
    float settle=Time.realtimeSinceStartup+.55f;
    while(Time.realtimeSinceStartup<settle && failure=="")
    {
        yield return null;pos=cat.transform.position;
        if(!Floor(pos).collider || !cc.isGrounded || Side(pos)>.04f || (pos-previous).magnitude>.38f || !reader.IsGameplay)
            failure="Caída o retorno al soltar el mando.";
        previous=pos;
    }
    Log("Final "+pos.ToString("F3")+" extremo alcanzado="+maxSide.ToString("F3")+" barrera="+barrierName+" distancia mínima="+nearestBarrier.ToString("F3"));
    string picture=Path.Combine(dir,"final.png");
    ScreenCapture.CaptureScreenshot(picture);
    var timeout=Time.realtimeSinceStartup+8f;
    while((!File.Exists(picture)||new FileInfo(picture).Length<1024) && Time.realtimeSinceStartup<timeout) yield return null;
    if(!File.Exists(picture)||new FileInfo(picture).Length<1024) throw new Exception("Falta la captura final.");
    if(failure!="") throw new Exception(failure);
    Log("FIN · La barrera bloquea el hueco entre tramos sin caída ni retorno");
}
IEnumerator Guard()
{
    var test=Test();
    while(true)
    {
        bool more;
        try { more=test.MoveNext(); }
        catch(Exception e) { Log("FALLO · "+e); break; }
        if(!more) break;
        yield return test.Current;
    }
    Finish();
}
exit = change=>{if(change==PlayModeStateChange.ExitingPlayMode) { Log("FALLO · Play interrumpido"); Finish(); }};
load = (scene,mode)=>{
    var saves=UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach(var save in saves){campaign.SetValue(save,slot); standalone.SetValue(save,slot);}
    if(scene.name!="PantanoOlvido" || saves.Length!=1 || saves[0].FilePath!=slot) { Log("FALLO · Escena o ranura inesperada"); EditorApplication.isPlaying=false; return; }
    saves[0].StartCoroutine(Guard());
};
try
{
    InputSystem.settings=settings;
    foreach(var device in InputSystem.devices.ToArray()) if(device.enabled){muted.Add(device);InputSystem.DisableDevice(device);}
    pad=InputSystem.AddDevice<Gamepad>("Ensayo del borde del Coro");
    SceneManager.sceneLoaded+=load;
    EditorApplication.playModeStateChanged+=exit;
    if(!SaveSystem.LoadFile(seed,"PantanoOlvido",db)) throw new Exception("No se pudo cargar la semilla.");
}
catch { Finish(); throw; }
return dir;
