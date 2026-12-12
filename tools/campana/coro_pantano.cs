// Desde la raíz del repositorio, con el turno de Unity reservado, iniciar Play en Inicio sin pausar.
// unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/coro_pantano.cs
// La CLI devuelve una carpeta privada con la semilla y recorrido.txt. Esperar FIN o FALLO y salir de Play.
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
if(!File.Exists(source)) throw new FileNotFoundException("Falta la semilla histórica del Coro.",source);
string dir=Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),"bosque-coro-pantano-"+Guid.NewGuid().ToString("N"))).FullName;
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
    var inter = cat.GetComponent<Interactor>();
    var pipe = UnityEngine.Object.FindObjectsByType<SwampChorusPipe>().Single(p => p.name == "Conducto del este");
    float deadline = Time.realtimeSinceStartup + 10f;
    while ((!reader.IsGameplay || cat.IsLocked) && Time.realtimeSinceStartup < deadline) yield return null;
    if (!reader.IsGameplay || cat.IsLocked) throw new Exception("Exploración sin control en la semilla.");
    // Eje del último tramo de coro-centro en trazado.json, desde el meandro hacia la terraza.
    var route = new[] { new Vector3(-3.194f,0,17.570f),new Vector3(-3.618f,.888f,19.864f),
        new Vector3(-3.2f,.888f,20.35f),new Vector3(-2f,.888f,20.65f),new Vector3(-1.99f,.888f,21.26f) };
    bool External(RaycastHit hit) => !hit.collider.transform.IsChildOf(cat.transform);
    RaycastHit Ground(Vector3 p,float top,float distance) => Physics.RaycastAll(new Vector3(p.x,top,p.z),Vector3.down,distance,~0,QueryTriggerInteraction.Ignore)
        .Where(h=>External(h) && h.normal.y>.65f).OrderBy(h=>h.distance).FirstOrDefault();
    string Describe(RaycastHit h) => h.collider ? h.collider.name+" y="+h.point.y.ToString("F3") : "ninguno";
    Vector3 Flat(Vector3 v) => Vector3.ProjectOnPlane(v,Vector3.up);
    var floor = Ground(route[0],.5f,.9f);
    if (!floor.collider || Mathf.Abs(floor.point.y)>.18f) throw new Exception("Falta el pie de la escalera del meandro.");
    cat.Teleport(floor.point+Vector3.up*.025f,Quaternion.LookRotation(Flat(route[1]-route[0])));
    for (int i=0;i<4;i++) yield return null;
    string failure = "";
    if(!pipe.IsAlive || pipe.Broken || pipe.Open) failure="El conducto oriental no empieza vivo, cerrado e intacto.";
    Log("Desde "+floor.point.ToString("F3")+" sobre "+floor.collider.name+"; conducto oriental "+pipe.transform.position.ToString("F3"));
    var prev=cat.transform.position;
    float lastLog=-1;
    for(int leg=1;leg<route.Length && failure=="";leg++)
    {
        var goal=route[leg];
        var until=Time.realtimeSinceStartup+7f;
        // En el último tramo la cápsula del gato debe quedarse al sur del collider del tubo.
        float tolerance=leg==4?.20f:.12f;
        while(Flat(cat.transform.position-goal).magnitude>tolerance && Time.realtimeSinceStartup<until)
        {
            var pos=cat.transform.position;
            var dirWorld=Flat(goal-pos).normalized;
            var stick=new Vector2(Vector3.Dot(dirWorld,cat.WorldDirection(Vector2.right)),Vector3.Dot(dirWorld,cat.WorldDirection(Vector2.up))).normalized;
            InputSystem.QueueStateEvent(pad,new GamepadState{leftStick=stick*.8f});
            yield return null;
            pos=cat.transform.position;
            var support=Ground(pos,pos.y+.18f,.52f);
            if(Time.time-lastLog>=.12f)
            {
                var barrier=Physics.SphereCastAll(pos+Vector3.up*(cc.stepOffset+.12f),cc.radius*.75f,dirWorld,.55f,~0,QueryTriggerInteraction.Ignore)
                    .Where(h=>External(h) && Vector3.Dot(h.normal,dirWorld)<-.25f).OrderBy(h=>h.distance).FirstOrDefault();
                Log("Paso "+leg+" "+pos.ToString("F3")+" piso="+Describe(support)+" barrera="+Describe(barrier)+" grounded="+cc.isGrounded);
                lastLog=Time.time;
            }
            if(Vector3.Distance(prev,pos)>.8f || pos.y<(leg==1?-.25f:.66f) || !reader.IsGameplay)
                failure="Caída, recolocación o pérdida de control en tramo "+leg;
            if(leg>=2 && !support.collider) failure="Sin apoyo físico dentro de la terraza, tramo "+leg;
            prev=pos;
            if(failure!="") break;
        }
        InputSystem.QueueStateEvent(pad,new GamepadState());
        yield return null;
        var reached=cat.transform.position;
        var ground=Ground(reached,reached.y+.16f,.40f);
        Log("Hito "+leg+" destino="+goal.ToString("F3")+" real="+reached.ToString("F3")+" piso="+Describe(ground));
        if(failure=="" && (Flat(reached-goal).magnitude>tolerance+.05f || !ground.collider || Mathf.Abs(reached.y-.91f)>.18f))
            failure="Hito "+leg+" sin alcanzar sobre el suelo de la terraza.";
    }
    var end=cat.transform.position;
    var direction=Flat(pipe.transform.position-end);
    var frame=Camera.main.WorldToViewportPoint(pipe.transform.position+Vector3.up*.40f);
    Log("Aproximación final "+end.ToString("F3")+" distancia="+direction.magnitude.ToString("F2")+" ángulo frontal="+Vector3.Angle(cat.transform.forward,direction).ToString("F1")
        +" conductoEnVisor="+frame.ToString("F2")+" focoInteracción="+(inter.Current?.Prompt??"ninguno"));
    if(failure=="")
    {
        InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.North));
        for(int i=0;i<3;i++) yield return null;
        InputSystem.QueueStateEvent(pad,new GamepadState());
        var until=Time.realtimeSinceStartup+1.6f;
        while(!pipe.Open && Time.realtimeSinceStartup<until) yield return null;
        Log("Pulso con mando · abierto="+pipe.Open+" roto="+pipe.Broken);
        if(!pipe.Open || pipe.Broken) failure="El pulso no abrió el conducto oriental intacto.";
    }
    if(failure=="")
    {
        yield return null;
        InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.West));
        for(int i=0;i<3;i++) yield return null;
        InputSystem.QueueStateEvent(pad,new GamepadState());
        var until=Time.realtimeSinceStartup+1.6f;
        while(!pipe.Broken && Time.realtimeSinceStartup<until) yield return null;
        bool flag=SwampInvestigation.Has(SwampInvestigation.Pipe+"2");
        Log("Zarpazo con mando · roto="+pipe.Broken+" bandera oriental="+flag);
        if(!pipe.Broken || !flag) failure="El zarpazo no rompió el conducto oriental de la campaña.";
    }
    var final=cat.transform.position;
    var supportFinal=Ground(final,final.y+.16f,.4f);
    Log("Final físico "+final.ToString("F3")+" piso="+Describe(supportFinal)+" grounded="+cc.isGrounded);
    if(failure=="" && (!supportFinal.collider || final.y<.66f || !cc.isGrounded)) failure="Falta apoyo tras el combate.";
    string picture=Path.Combine(dir,"final.png");
    ScreenCapture.CaptureScreenshot(picture);
    var timeout=Time.realtimeSinceStartup+8f;
    while((!File.Exists(picture)||new FileInfo(picture).Length<1024) && Time.realtimeSinceStartup<timeout) yield return null;
    if(!File.Exists(picture)||new FileInfo(picture).Length<1024) throw new Exception("Falta la captura final.");
    if(failure!="") throw new Exception(failure);
    Log("FIN · Escalera central, centro de la terraza y conducto oriental roto con pulso y zarpazo");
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
