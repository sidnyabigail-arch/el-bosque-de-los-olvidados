// Ejecutar desde Inicio en Play, sin pausar y con turno de Editor. La CLI devuelve el directorio privado de la toma.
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
using UnityEngine.SceneManagement;
using ElBosque.Interaction;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().path != "Assets/_Project/Scenes/Inicio.unity")
    throw new InvalidOperationException("Arrancar en Inicio, en Play sin pausar.");
if (UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include).Length != 0)
    throw new InvalidOperationException("Ya hay una ranura de partida cargada en esta sesión.");
string raiz = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
string originalSemilla = Path.Combine(raiz, "Art/AldeaSumergida/expedicion/revision-2026-12-12/diseno-taller/semilla.json");
if (!File.Exists(originalSemilla))
    throw new InvalidOperationException("Falta el guardado de partida " + originalSemilla);
string dir = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "bosque-vistas-relojero-" + Guid.NewGuid().ToString("N"))).FullName;
File.Copy(originalSemilla, Path.Combine(dir, "semilla.json"));
string Seed() => Path.Combine(dir,"semilla.json");
string Slot() => Path.Combine(dir,"guardado.json");
string log = Path.Combine(dir, "recorrido.txt");
var flags = BindingFlags.NonPublic | BindingFlags.Instance;
var fileName = typeof(SaveSystem).GetField("fileName", flags);
var standalone = typeof(SaveSystem).GetField("standaloneFile", flags);
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
if (!db || fileName == null || standalone == null || !File.Exists(Seed())) throw new InvalidOperationException("Faltan la semilla, la base de datos o los campos de ranura.");


UnityEngine.Events.UnityAction<Scene, LoadSceneMode> onLoad = null;
Action<PlayModeStateChange> onExit = null;
void Finish()
{
    SceneManager.sceneLoaded -= onLoad;
    EditorApplication.playModeStateChanged -= onExit;
}
void Record(string line) => File.AppendAllText(log, line + "\n");
IEnumerator Sequence(SaveSystem save)
{
    yield return null;
    var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var inter=cat.GetComponent<Interactor>();
    var village=UnityEngine.Object.FindAnyObjectByType<FloodedVillage>();
    var cam=Camera.main;
    var director=cam.GetComponent<ElBosque.Cameras.CameraDirector>();
    var room=village.transform.Find("Interior de la casa del relojero");
    var clock=room.Find("Reloj de los tres registros");
    void Need(bool ok,string text){if(!ok)throw new InvalidOperationException(text);}
    PersistentInteractable Spot(string id){
        var matches=village.GetComponentsInChildren<PersistentInteractable>(true).Where(s=>s.PersistentId==id).ToArray();
        if(matches.Length!=1)throw new InvalidOperationException("Se esperaba una instancia de "+id+" en la Aldea; encontradas "+matches.Length);
        return matches[0];
    }
    string Pos(Vector3 p)=>p.ToString("F3");
    string Foco()=>inter.Current is PersistentInteractable item?item.PersistentId:inter.Current?.Prompt??"ninguno";
    void Medir(string name,Camera c){
        Record(name+" · modo="+director.Target+" zona="+director.Zone?.ZoneId+" actor="+Pos(cat.transform.position)+
            " actorLocal="+Pos(room.InverseTransformPoint(cat.transform.position))+" yawActor="+cat.transform.eulerAngles.y.ToString("F1")+
            " cámara="+Pos(c.transform.position)+" giro="+Pos(c.transform.eulerAngles)+" FOV="+c.fieldOfView.ToString("F1")+
            " foco="+Foco()+" "+inter.CurrentAvailability+" inspección="+director.ActiveInspection?.PersistentId+
            " relojViewport="+Pos(c.WorldToViewportPoint(clock.position+Vector3.up*.55f)));
    }
    IEnumerator Esperar(Func<bool> condicion,string nombre){
        float t=Time.realtimeSinceStartup+8;
        while(!condicion()&&Time.realtimeSinceStartup<t)yield return null;
        Need(condicion(),nombre);
    }
    IEnumerator Foto(string name){
        yield return new WaitForEndOfFrame();
        Medir(name,cam);
        var imagen=ScreenCapture.CaptureScreenshotAsTexture();
        try{Need(imagen && imagen.width>0,"No se obtuvo imagen");File.WriteAllBytes(Path.Combine(dir,name+".png"),imagen.EncodeToPNG());}
        finally{if(imagen)UnityEngine.Object.Destroy(imagen);}
    }
    void Orientar(Vector3 pies,Vector3 mirada){
        var frente=Vector3.ProjectOnPlane(mirada-pies,Vector3.up);
        cat.Teleport(pies,Quaternion.LookRotation(frente));
    }
    IEnumerator Puerta(string id,Vector3 pies,bool dentro){
        var p=Spot("sumergida."+id);
        Orientar(pies,p.InteractionPoint);
        yield return new WaitForSeconds(.45f);
        Need(p.GetAvailability(inter,out _)==Availability.Ready,"Puerta no disponible: "+id);
        p.Interact(inter);
        yield return new WaitForSeconds(.25f);
        yield return Esperar(()=>director.IsCameraSafe&&!cat.IsLocked && (cat.transform.position.x>60)==dentro,"No completó "+id);
        yield return new WaitForSeconds(.25f);
    }
    Need(save.FilePath==Slot()&&room&&clock&&FloodedVillage.H(FloodedVillage.Register),"Falta registro, taller o ranura");
    yield return Esperar(()=>director.IsCameraSafe&&!cat.IsLocked&&director.CanInspect,"La carga no entregó el control");
    yield return Puerta("puerta_frontal",new Vector3(7.50f,2.05f,6.95f),true);
    yield return Foto("01-puerta-terraza");
    yield return Puerta("salida_costado",room.TransformPoint(new Vector3(1.55f,.02f,-.45f)),false);
    yield return Puerta("puerta_costado",new Vector3(9f,2.05f,9.08f),true);
    Need(FloodedVillage.H(FloodedVillage.Front)&&FloodedVillage.H(FloodedVillage.Side),"Falta uno de los accesos");
    yield return Foto("02-puerta-lateral");
    yield return Esperar(()=>room.GetComponentsInChildren<FloodedStation>(true).Count(s=>s.PersistentId!=null && s.PersistentId.StartsWith("sumergida.reloj.rastro_"))==3,"No aparecieron los tres vestigios dinámicos del taller");
    var orden=Spot("sumergida.reloj.rastro_1");
    var lateral=room.TransformPoint(new Vector3(1.55f,.02f,-.45f));
    Orientar(lateral,orden.InteractionPoint);
    yield return new WaitForSeconds(.65f);
    yield return Foto("03-lateral-orden");
    // Cámara adicional de diagnóstico. La cámara principal conserva su posición y sus ajustes.
    var obj=new GameObject("Vista temporal del taller");
    var extra=obj.AddComponent<Camera>();
    var rt=RenderTexture.GetTemporary(1200,675,24);
    var previous=RenderTexture.active;
    Texture2D png=null;
    try{
        extra.enabled=false;extra.CopyFrom(cam);extra.enabled=false;extra.targetTexture=rt;extra.aspect=1200f/675f;
        extra.orthographic=false;extra.fieldOfView=70;extra.nearClipPlane=.06f;
        extra.transform.position=room.TransformPoint(new Vector3(0,1.63f,-1.87f));
        extra.transform.LookAt(room.TransformPoint(new Vector3(0,.95f,1.55f)));
        var request=new UnityEngine.Rendering.RenderPipeline.StandardRequest{destination=rt};
        Need(UnityEngine.Rendering.RenderPipeline.SupportsRenderRequest(extra,request),"La canalización no admite la vista amplia");
        UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(extra,request);
        RenderTexture.active=rt;png=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);
        png.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);png.Apply();
        File.WriteAllBytes(Path.Combine(dir,"04-amplio-reloj.png"),png.EncodeToPNG());Medir("04-amplio-reloj",extra);
    }finally{
        RenderTexture.active=previous;extra.targetTexture=null;
        RenderTexture.ReleaseTemporary(rt);if(png)UnityEngine.Object.Destroy(png);UnityEngine.Object.Destroy(obj);
    }
    const string equipajeId="sumergida.reloj.rastro_0";
    var equipaje=Spot(equipajeId);
    var modelo=room.GetComponentsInChildren<MeshFilter>(true).Single(f=>f.sharedMesh && f.sharedMesh.name=="Equipaje");
    var etiqueta=modelo.transform.TransformPoint(new Vector3(.005f,.185f,-.071f));
    var origenVisual=modelo.transform.position;
    var diferencia=Vector3.ProjectOnPlane(equipaje.InteractionPoint-origenVisual,Vector3.up).magnitude;
    Record($"Equipaje · centro visual={Pos(room.InverseTransformPoint(origenVisual))} estación={Pos(room.InverseTransformPoint(equipaje.InteractionPoint))} desfase horizontal={diferencia:F3} m");
    bool focoCorrecto=true;
    foreach(var muestra in new[]{("sur",new Vector3(etiqueta.x,room.position.y+.02f,etiqueta.z-.26f)),
                                ("desde la puerta lateral",new Vector3(origenVisual.x+.53f,room.position.y+.02f,etiqueta.z-.05f))})
    {
        Need(!FloodedVillage.H(equipajeId),"El equipaje ya fue reconocido antes de comprobar el foco");
        // El bono de retención no debe ayudar a la segunda muestra; volver al
        // umbral lateral hasta perder por completo el foco de la maleta.
        Orientar(lateral,orden.InteractionPoint);
        yield return Esperar(()=>object.ReferenceEquals(inter.Current,orden),"No se recuperó el foco independiente de la orden en la puerta lateral");
        Need(cat.IsSpaceFree(muestra.Item2),"El suelo de la muestra está ocupado: "+muestra.Item1);
        Orientar(muestra.Item2,etiqueta);
        yield return new WaitForSeconds(.55f);
        var listo=object.ReferenceEquals(inter.Current,equipaje)&&inter.CurrentAvailability==Availability.Ready;
        var pies=cat.transform.position;
        float distancia=Vector3.ProjectOnPlane(pies-etiqueta,Vector3.up).magnitude;
        Record($"{(listo?"OK":"DISCREPANCIA")} · {muestra.Item1} mirando la etiqueta · pies={Pos(room.InverseTransformPoint(pies))} distancia horizontal a etiqueta={distancia:F3} m · foco={Foco()} {inter.CurrentAvailability} reconocido={FloodedVillage.H(equipajeId)}");
        yield return Foto(muestra.Item1=="sur" ? "aproximacion-sur" : "aproximacion-lateral");
        focoCorrecto &= listo;
    }
    Need(focoCorrecto&&diferencia<.015f,"La maleta no adquirió foco desde ambos lados o su estación no coincide con su centro visual");
    Vector3[] piesRastro={new Vector3(-.48f,.02f,-1.27f),new Vector3(.67f,.02f,-.38f),new Vector3(1.63f,.65f,.93f)};
    for(int i=0;i<3;i++){
        var id="sumergida.reloj.rastro_"+i;
        var trace=Spot(id);
        Orientar(room.TransformPoint(piesRastro[i]),trace.InteractionPoint);
        yield return new WaitForSeconds(.55f);
        yield return Foto("05-vestigio-"+(i+1));
        Need(trace.GetAvailability(inter,out _)==Availability.Ready,"El vestigio no está disponible: "+id);
        trace.Interact(inter);
        yield return Esperar(()=>FloodedVillage.H(id),"No se reconoció "+id);
        Record("OK · Vestigio "+(i+1)+" reconocido en orden");
    }
    for(int i=0;i<3;i++){
        village.TurnDial(i);
        yield return new WaitForSeconds(.85f);
        var page=(InspectionPoint)Spot(FloodedVillage.Date(i));
        Need(village.DateIndex==i&&page.gameObject.activeInHierarchy,"El dial no presentó "+page.PersistentId);
        Orientar(room.TransformPoint(new Vector3(.80f,.65f,.95f)),page.InteractionPoint);
        yield return new WaitForSeconds(.65f);
        yield return Foto("06-escritorio-"+(i+1));
        Need(page.GetAvailability(inter,out _)==Availability.Ready,"La hoja no se puede leer");
        page.Interact(inter);
        yield return Esperar(()=>director.ActiveInspection==page,"No abrió INS para "+page.PersistentId);
        yield return new WaitForSeconds(1.4f);
        yield return Foto("07-INS-"+(i+1));
        var vertices=new List<Vector3>();
        foreach(var filter in page.GetComponentsInChildren<MeshFilter>()){
            var mesh=filter.sharedMesh;var renderer=filter.GetComponent<Renderer>();
            if(!mesh||!renderer||!renderer.enabled)continue;
            var b=mesh.bounds;
            for(int k=0;k<8;k++){
                var corner=b.center+Vector3.Scale(b.extents,new Vector3((k&1)==0?-1:1,(k&2)==0?-1:1,(k&4)==0?-1:1));
                vertices.Add(cam.WorldToViewportPoint(filter.transform.TransformPoint(corner)));
            }
        }
        if(vertices.Count>0)Record("INS "+(i+1)+" · envolvente de mallas en pantalla (0–1) x="+vertices.Min(v=>v.x).ToString("F3")+".."+vertices.Max(v=>v.x).ToString("F3")+" y="+vertices.Min(v=>v.y).ToString("F3")+".."+vertices.Max(v=>v.y).ToString("F3")+" profundidad mínima="+vertices.Min(v=>v.z).ToString("F3"));
        director.CloseInspection();
        yield return Esperar(()=>!director.ActiveInspection&&director.IsCameraSafe&&director.CanInspect,"No devolvió TER");
        Need(page.WasRead,"El pliego no se registró al cerrar");
    }
    Record("FIN · Dos accesos abiertos, tres vestigios reconocidos y tres lecturas INS cerradas en la copia privada.");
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

    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(Seed(), "AldeaSumergida", db)) throw new InvalidOperationException("No pudo cargarse la semilla");
}
catch { Finish(); throw; }
return dir;
