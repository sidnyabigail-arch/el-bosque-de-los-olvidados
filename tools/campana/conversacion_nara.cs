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
using ElBosque.Regiones.Cumbres;
using ElBosque.Dialogue;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar desde Inicio en Play sin pausar.");
if (UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include).Length != 0)
    throw new InvalidOperationException("Inicio ya tiene una ranura activa.");
string raiz = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
string originalSemilla = Path.Combine(raiz, "Art/CumbresEco/expedicion/revision-2026-12-12/hogar-de-nara/entrada.json");
if (!File.Exists(originalSemilla))
    throw new InvalidOperationException("Falta el guardado de partida " + originalSemilla);
string dir = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "bosque-conversacion-nara-1212/" + "toma-" + Guid.NewGuid().ToString("N"))).FullName;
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
    var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var inter=cat.GetComponent<Interactor>();
    var reader=cat.GetComponent<PlayerInputReader>();
    var tower=UnityEngine.Object.FindAnyObjectByType<NaraTower>();
    var room=tower.transform;
    var director=Camera.main.GetComponent<CameraDirector>();
    var dialog=UnityEngine.Object.FindAnyObjectByType<DialogueRunner>();
    var nara=room.Find("Nara");
    var cups=room.Cast<Transform>().Where(t=>t.name=="TazaDelTaller").OrderBy(t=>t.localPosition.x).ToArray();
    if(!nara||cups.Length!=2)throw new Exception("Faltan Nara o las tazas originales de la mesa");
    var rest=cups[0].localPosition;
    var head=nara.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>string.Equals(t.name,"Cabeza",StringComparison.OrdinalIgnoreCase)||string.Equals(t.name,"Head",StringComparison.OrdinalIgnoreCase));
    var visuales=nara.GetComponentsInChildren<SkinnedMeshRenderer>(true);
    Vector3 Cara()
    {
        if(head)return head.position+Vector3.up*.07f;
        if(visuales.Length==0)return nara.position+Vector3.up*.78f;
        var bounds=visuales[0].bounds;
        foreach(var r in visuales)bounds.Encapsulate(r.bounds);
        return new Vector3(bounds.center.x,bounds.min.y+bounds.size.y*.77f,bounds.center.z);
    }
    var names=room.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.sharedMesh && m.GetComponent<MeshRenderer>() && m.GetComponent<MeshRenderer>().enabled).Select(m=>m.sharedMesh.name).ToHashSet();
    var nuevas=new[]{"TazaDeNara","TazaDeAlma","DespensaDeInvierno","RepisaDeAfinacion"};
    int presentes=nuevas.Count(names.Contains);
    Log("Versión · "+(presentes==0?"base":presentes==nuevas.Length?"CasaNaraInvierno_v1":"montaje parcial")+" · "+string.Join(", ",nuevas.Where(names.Contains)));
    if(presentes>0&&presentes<nuevas.Length)throw new Exception("Falta parte del montaje nuevo");
    IEnumerator Esperar(Func<bool> ok,string motivo)
    {
        var end=Time.realtimeSinceStartup+12f;
        while(!ok()&&Time.realtimeSinceStartup<end)yield return null;
        if(!ok())throw new Exception(motivo+" · foco "+inter.Current?.Prompt+" · "+dialog.CurrentLine?.text);
    }
    IEnumerator Sur()
    {
        InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.South));
        for(int i=0;i<3;i++)yield return null;
        InputSystem.QueueStateEvent(pad,new GamepadState());
        for(int i=0;i<4;i++)yield return null;
    }
    IEnumerator Usar(string id,Vector3 pos)
    {
        var s=room.GetComponentsInChildren<TowerStation>().Single(t=>t.PersistentId=="cumbres.torre."+id+".0");
        var at=room.TransformPoint(pos);
        if(!cat.IsSpaceFree(at))throw new Exception("Punto ocupado para "+id);
        cat.Teleport(at,Quaternion.LookRotation(Vector3.ProjectOnPlane(s.InteractionPoint-at,Vector3.up)));
        yield return Esperar(()=>object.ReferenceEquals(inter.Current,s)&&inter.CurrentAvailability==Availability.Ready,id);
        Log("Interacción · "+inter.Current.Prompt);
        yield return Sur();
    }
    void FotoMesa(string archivo)
    {
        // Vista de prueba dentro de la estancia. La cámara de conversación sigue dirigiendo la partida.
        var pos=room.TransformPoint(new Vector3(-.53f,1.34f,-1.12f));
        var marcas=new[]{Cara(),cups[0].position+Vector3.up*.06f,cups[1].position+Vector3.up*.06f};
        var centro=(marcas[0]*1.7f+marcas[1]+marcas[2])/3.7f;
        var go=new GameObject("Encuadre de las dos tazas");
        var cam=go.AddComponent<Camera>();
        var rt=RenderTexture.GetTemporary(1200,675,24);
        var activo=RenderTexture.active;Texture2D imagen=null;
        try
        {
            cam.CopyFrom(Camera.main);cam.enabled=false;cam.orthographic=false;cam.ResetProjectionMatrix();cam.aspect=1200f/675;cam.targetTexture=rt;
            cam.nearClipPlane=.04f;cam.fieldOfView=34f;cam.transform.position=pos;cam.transform.LookAt(centro);
            var puntos=marcas.Select(v=>cam.WorldToViewportPoint(v)).ToArray();
            if(puntos.Any(v=>v.z<=0||v.x<.06f||v.x>.94f||v.y<.06f||v.y>.94f))throw new Exception("Encuadre de mesa incompleto");
            Log(archivo+" · rostro y tazas (viewport) "+string.Join(" / ",puntos.Select(v=>v.ToString("F3"))));
            var request=new UnityEngine.Rendering.RenderPipeline.StandardRequest{destination=rt};
            if(!UnityEngine.Rendering.RenderPipeline.SupportsRenderRequest(cam,request))throw new Exception("La canalización no admite captura complementaria");
            UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(cam,request);
            RenderTexture.active=rt;imagen=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);
            imagen.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);imagen.Apply();
            File.WriteAllBytes(Path.Combine(dir,archivo+".png"),imagen.EncodeToPNG());
        }
        finally
        {
            RenderTexture.active=activo;cam.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
            if(imagen)UnityEngine.Object.Destroy(imagen);UnityEngine.Object.Destroy(go);
        }
    }
    IEnumerator Linea(string quien,string texto)
    {
        yield return Esperar(()=>dialog.IsRunning&&dialog.Speaker==quien&&dialog.CurrentLine.text.Contains(texto),"Falta "+texto);
        Log(quien+" · "+dialog.CurrentLine.text);
    }
    yield return Esperar(()=>reader.IsGameplay && director.IsCameraSafe && director.Target==CameraDirector.Mode.Ter,"No recuperó TER");
    yield return Usar("Pantry",new Vector3(-2.68f,.025f,-.43f));
    yield return Usar("FamilyPhoto",new Vector3(-3.04f,.025f,-1.50f));
    var lado=new Vector3(-.37f,.025f,.16f);
    yield return Usar("Table",lado);
    yield return Linea("Nara","patas llenas de barro"); yield return Sur();
    yield return Linea("Tú","Soy su hijo"); yield return Sur();
    yield return Linea("Nara","qué más llevas"); yield return Sur();
    yield return Esperar(()=>reader.IsGameplay&&director.CanInspect,"El saludo no devolvió el control");
    yield return Usar("Table",lado);
    yield return Linea("Nara","letra en el reverso"); yield return Sur();
    yield return Linea("Tú","Está viva"); yield return Sur();
    yield return Linea("Nara","Entonces encontró un lugar donde vivir");
    yield return new WaitForSecondsRealtime(1.3f);
    ScreenCapture.CaptureScreenshot(Path.Combine(dir,"charla-juego.png"));
    yield return new WaitForEndOfFrame();
    FotoMesa("charla-dos-tazas");
    yield return Sur();
    yield return Esperar(()=>cups[0].localPosition.x-rest.x>.008f,"Nara no movió la taza");
    float dx=cups[0].localPosition.x-rest.x;
    if(dx<.17f)FotoMesa("gesto");
    yield return Esperar(()=>Mathf.Abs(cups[0].localPosition.x-rest.x-.18f)<.003f&&Mathf.Abs(cups[0].localPosition.y-rest.y)<.003f,"La taza no llegó al final del gesto");
    yield return Esperar(()=>File.Exists(Path.Combine(dir,"charla-juego.png")),"Falta la captura original de Play");
    Log("FIN · reacción de Nara, dos tazas y entrega de la taza a 18 cm");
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
    if(scene.name!="CumbresEco" || saves.Length!=1 || saves[0].FilePath!=slot) { Log("FALLO · Escena o ranura inesperada"); EditorApplication.isPlaying=false; return; }
    saves[0].StartCoroutine(Guard());
};
try
{
    InputSystem.settings=settings;
    foreach(var device in InputSystem.devices.ToArray()) if(device.enabled){muted.Add(device);InputSystem.DisableDevice(device);}
    pad=InputSystem.AddDevice<Gamepad>("Conversación privada de Nara");
    SceneManager.sceneLoaded+=load;
    EditorApplication.playModeStateChanged+=exit;
    if(!SaveSystem.LoadFile(seed,"CumbresEco",db)) throw new Exception("No se pudo cargar la semilla.");
}
catch { Finish(); throw; }
return dir;
