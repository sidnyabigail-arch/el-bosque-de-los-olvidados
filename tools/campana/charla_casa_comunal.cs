// Ejecutar desde Inicio en Play, sin pausar y con turno de Editor. La CLI devuelve el directorio privado de la toma.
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
using ElBosque.Dialogue;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar desde Inicio en Play sin pausar.");
if (UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include).Length != 0)
    throw new InvalidOperationException("Inicio ya tiene una ranura activa.");
string raiz = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
string originalSemilla = Path.Combine(raiz, "Art/Valdara/jugabilidad/defensa/revision-2026-12-12/casa-comunal/entrada.json");
if (!File.Exists(originalSemilla))
    throw new InvalidOperationException("Falta el guardado de partida " + originalSemilla);
string dir = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "bosque-charla-comunal-" + Guid.NewGuid().ToString("N"))).FullName;
File.Copy(originalSemilla, Path.Combine(dir, "entrada.json"));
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
    CatMotor cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var inter=cat.GetComponent<Interactor>();
    var director=Camera.main.GetComponent<CameraDirector>();
    var dialog=UnityEngine.Object.FindAnyObjectByType<DialogueRunner>();
    var stations=UnityEngine.Object.FindObjectsByType<VillageCrisisStation>(FindObjectsInactive.Include);
    VillageCrisisStation Est(string act)=>stations.Single(v=>v.PersistentId=="valdara.crisis."+act+".0");
    var room=Est("enterhall").transform;
    var hall=Est("leavehall").transform.parent;
    var cellar=Est("leavecellar").transform.parent;
    var echo=Est("inspectecho").transform.parent;
    bool nuevo=false;
    Exception falloContraplano=null;
    IEnumerator Esperar(Func<bool> ok,string que,float max=12f)
    {
        var fin=Time.realtimeSinceStartup+max;
        while(!ok() && Time.realtimeSinceStartup<fin)yield return null;
        if(!ok())throw new Exception(que+" · foco "+inter.Current?.Prompt+" · "+cat.transform.position);
    }
    IEnumerator Pulsar(GamepadButton boton)
    {
        InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(boton));
        for(int i=0;i<3;i++)yield return null;
        InputSystem.QueueStateEvent(pad,new GamepadState());
        for(int i=0;i<4;i++)yield return null;
    }
    IEnumerator Usar(Interactable station,Vector3 feet)
    {
        if(!cat.IsSpaceFree(feet))throw new Exception("Posición ocupada para "+station.name+" "+feet);
        var facing=Vector3.ProjectOnPlane(station.InteractionPoint-feet,Vector3.up);
        cat.Teleport(feet,Quaternion.LookRotation(facing));
        yield return Esperar(()=>object.ReferenceEquals(inter.Current,station)&&inter.CurrentAvailability==Availability.Ready,station.name);
        Log("Interacción · "+inter.Current.Prompt);
        yield return Pulsar(GamepadButton.South);
    }
    bool EnPantalla(Vector3 v)=>v.z>0f && v.x>=.02f && v.x<=.98f && v.y>=.02f && v.y<=.98f;
    void Contraplano()
    {
        // TER no acepta giro libre durante el diálogo. Usamos la cámara principal de Play
        // durante un pase síncrono. Se conserva la pose original y el orden del diálogo.
        var cam=Camera.main;
        var antes=cam.transform.position;
        var giro=cam.transform.rotation;
        var renderAnterior=RenderTexture.active;
        int ancho=Mathf.Max(1,cam.pixelWidth), alto=Mathf.Max(1,cam.pixelHeight);
        var rt=RenderTexture.GetTemporary(ancho,alto,24);
        Texture2D foto=null;
        try
        {
            var ojo=hall.TransformPoint(new Vector3(1.70f,1.58f,3.43f));
            var foco=hall.TransformPoint(new Vector3(-.10f,.96f,-.35f));
            cam.transform.SetPositionAndRotation(ojo,Quaternion.LookRotation(foco-ojo,hall.up));
            var solicitud=new RenderPipeline.StandardRequest{destination=rt};
            if(!RenderPipeline.SupportsRenderRequest(cam,solicitud))
                throw new Exception("La canalización no admite el contraplano de la cámara principal");
            RenderPipeline.SubmitRenderRequest(cam,solicitud);

            var gato=cam.WorldToViewportPoint(cat.transform.position+Vector3.up*.50f);
            var brumo=cam.WorldToViewportPoint(echo.position+Vector3.up*.67f);
            var entrada=cam.WorldToViewportPoint(hall.TransformPoint(new Vector3(0,1.12f,-3.80f)));
            var pared=hall.Find("HastialComunal");
            if(nuevo)
            {
                // Norte y sur comparten nombre. La entrada está en el hastial de Z negativa.
                pared=hall.Cast<Transform>().SingleOrDefault(h=>h.name=="HastialComunal" && h.localPosition.z<0f);
            }
            var visual=pared ? pared.GetComponent<MeshRenderer>() : null;
            bool paredVisible=visual && visual.enabled && visual.gameObject.activeInHierarchy &&
                GeometryUtility.TestPlanesAABB(GeometryUtility.CalculateFrustumPlanes(cam),visual.bounds);
            Log("Contraplano · gato "+gato.ToString("F3")+" · Brumo "+brumo.ToString("F3")+
                " · entrada "+entrada.ToString("F3")+" · hastial sur "+(nuevo?paredVisible.ToString():"base")+
                " · cámara "+ojo.ToString("F3"));

            RenderTexture.active=rt;
            foto=new Texture2D(ancho,alto,TextureFormat.RGB24,false);
            foto.ReadPixels(new Rect(0,0,ancho,alto),0,0);
            foto.Apply();
            File.WriteAllBytes(Path.Combine(dir,"contraplano.png"),foto.EncodeToPNG());
            if(!EnPantalla(gato)||!EnPantalla(brumo)||!EnPantalla(entrada)||(nuevo&&!paredVisible))
                throw new Exception("El contraplano dejó fuera a un personaje o la pared de entrada");
        }
        finally
        {
            cam.transform.SetPositionAndRotation(antes,giro);
            RenderTexture.active=renderAnterior;
            if(foto)UnityEngine.Object.Destroy(foto);
            RenderTexture.ReleaseTemporary(rt);
        }
    }
    IEnumerator Charla(string speaker,string[] textos,bool foto=false)
    {
        yield return Esperar(()=>dialog.IsRunning,"No se abrió el diálogo de "+speaker);
        for(int i=0;i<textos.Length;i++)
        {
            if(dialog.CurrentLine?.text?.Contains(textos[i])!=true)throw new Exception("Línea inesperada "+dialog.CurrentLine?.text);
            if(i==0 && dialog.Speaker!=speaker)throw new Exception("Hablante inesperado "+dialog.Speaker);
            Log("Línea "+(i+1)+" · "+dialog.Speaker+" · "+dialog.CurrentLine.text);
            if(foto && i==0)
            {
                yield return new WaitForSecondsRealtime(1.1f);
                Vector3 View(Transform obj,float y)=>Camera.main.WorldToViewportPoint(obj.position+Vector3.up*y);
                var gato=View(cat.transform,.50f); var brumo=View(echo,.67f);
                Log("Encuadre TER · gato "+gato.ToString("F3")+" · Brumo "+brumo.ToString("F3")+" · cámara "+Camera.main.transform.position.ToString("F3"));
                ScreenCapture.CaptureScreenshot(Path.Combine(dir,"charla.png"));
                yield return new WaitForEndOfFrame();
                if(!EnPantalla(gato)||!EnPantalla(brumo))
                    throw new Exception("Un personaje ha quedado fuera del encuadre original de TER");
                try { Contraplano(); }
                catch(Exception e) { falloContraplano=e; Log("Incidencia del contraplano · "+e.Message); }
            }
            yield return Pulsar(GamepadButton.South);
        }
        yield return Esperar(()=>!dialog.IsRunning,"El diálogo no terminó");
    }
    yield return Esperar(()=>VillageCrisis.BothRoads && director.IsCameraSafe,"Semilla anterior a evacuar los puentes");
    if(GameState.Reached(VillageCrisis.BrumoSeen)||GameState.Reached("valdara_casa_frase_repetida"))throw new Exception("Semilla posterior a la plaza");
    var witness=Est("witnessbrumo");
    yield return Usar(witness,witness.transform.parent.TransformPoint(new Vector3(0,.035f,1.48f)));
    yield return Charla("Brumo",new[]{"La reparación aguantará","Veo cómo sujeta"});
    yield return Esperar(()=>GameState.Reached(VillageCrisis.BrumoSeen),"Falta encuentro en la plaza");
    yield return null;
    nuevo=hall.GetComponentsInChildren<MeshFilter>(true).Any(m=>m.sharedMesh && m.sharedMesh.name=="ParedDelRoble");
    Log("Montaje tras encontrar a Brumo · "+(nuevo?"CasaComunal_v1":"base")+" · "+cat.transform.position);
    yield return Usar(Est("enterhall"),room.parent.TransformPoint(new Vector3(0,.036f,-.71f)));
    yield return Esperar(()=>director.Target==CameraDirector.Mode.Ter && director.IsCameraSafe && Vector3.Distance(cat.transform.position,hall.position)<4,"Entrada TER");
    yield return new WaitForSecondsRealtime(.6f);
    yield return Usar(Est("inspectecho"),hall.TransformPoint(new Vector3(.62f,.035f,.50f)));
    yield return Charla("Eco de Brumo",new[]{"Cada golpe es","Cada golpe es","Es la misma frase"},true);
    yield return Esperar(()=>GameState.Reached("valdara_casa_frase_repetida"),"Falta frase repetida");
    var surco=hall.GetComponentsInChildren<InspectionPoint>(true).Single(p=>p.PersistentId=="valdara.crisis.surco_de_la_casa");
    yield return Usar(surco,hall.TransformPoint(new Vector3(2.47f,.035f,1.52f)));
    yield return Esperar(()=>director.Target==CameraDirector.Mode.Ins && director.IsCameraSafe,"Cámara de inspección");
    yield return new WaitForSecondsRealtime(1.35f);
    yield return Pulsar(GamepadButton.East);
    yield return Esperar(()=>GameState.Reached(VillageCrisis.EchoExamined)&&director.IsCameraSafe,"Lectura del surco");
    yield return Usar(Est("dismissrefugees"),hall.TransformPoint(new Vector3(-1.45f,.035f,-.10f)));
    yield return Charla("Eco de Brumo",new[]{"Déjame quedarme","Te escucho"});
    yield return Esperar(()=>GameState.Reached(VillageCrisis.HouseEmpty)&&GameState.Reached(VillageCrisis.BrumoStay),"Salida de los refugiados");
    yield return Usar(Est("entercellar"),hall.TransformPoint(new Vector3(2.76f,.035f,1.86f)));
    yield return Esperar(()=>director.Target==CameraDirector.Mode.Iso&&director.IsCameraSafe&&Vector3.Distance(cat.transform.position,cellar.position)<4,"Llegada ISO");
    yield return new WaitForSecondsRealtime(.9f);
    ScreenCapture.CaptureScreenshot(Path.Combine(dir,"sotano.png"));
    yield return Esperar(()=>File.Exists(Path.Combine(dir,"sotano.png"))&&File.Exists(Path.Combine(dir,"charla.png")),"Faltan capturas");
    if(falloContraplano!=null)throw new Exception("Contraplano pendiente tras verificar charla y sótano",falloContraplano);
    if(!File.Exists(Path.Combine(dir,"contraplano.png")))throw new Exception("Falta la captura del contraplano");
    Log("FIN · charla, evacuación, dos conductos en ISO · "+(nuevo?"montaje nuevo":"montaje base"));
}
IEnumerator Guard()
{
    var stack=new Stack<IEnumerator>(); stack.Push(Test());
    while(stack.Count>0)
    {
        var top=stack.Peek();
        bool more;
        try { more=top.MoveNext(); } catch(Exception e){ Log("FALLO · "+e); break; }
        if(!more){stack.Pop(); continue;}
        if(top.Current is IEnumerator nested && !(nested is CustomYieldInstruction)){stack.Push(nested); continue;}
        yield return top.Current;
    }
    Finish();
}
exit = change=>{if(change==PlayModeStateChange.ExitingPlayMode) { Log("FALLO · Play interrumpido"); Finish(); }};
load = (scene,mode)=>{
    var saves=UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach(var save in saves){campaign.SetValue(save,slot); standalone.SetValue(save,slot);}
    if(scene.name!="Valdara" || saves.Length!=1 || saves[0].FilePath!=slot) { Log("FALLO · Escena o ranura inesperada"); EditorApplication.isPlaying=false; return; }
    saves[0].StartCoroutine(Guard());
};
try
{
    InputSystem.settings=settings;
    foreach(var device in InputSystem.devices.ToArray()) if(device.enabled){muted.Add(device);InputSystem.DisableDevice(device);}
    pad=InputSystem.AddDevice<Gamepad>("Ensayo privado casa comunal");
    SceneManager.sceneLoaded+=load;
    EditorApplication.playModeStateChanged+=exit;
    if(!SaveSystem.LoadFile(seed,"Valdara",db)) throw new Exception("No se pudo cargar la semilla.");
}
catch { Finish(); throw; }
return dir;
