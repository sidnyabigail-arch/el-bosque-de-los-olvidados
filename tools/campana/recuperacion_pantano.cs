// Desde la raíz del repositorio, con el turno de Unity reservado, iniciar Play en Inicio sin pausar.
// unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/recuperacion_pantano.cs
// La CLI devuelve una carpeta privada con la semilla y recorrido.txt. Esperar FIN o FALLO y salir de Play.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.Combat;
using ElBosque.Mission;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

if(!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name!="Inicio")
    throw new Exception("Iniciar desde Inicio en Play sin pausar.");
string source=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/PantanoOlvido/jugabilidad/revision-2026-12-12/caida-coro/caida-coro.json"));
if(!File.Exists(source)) throw new FileNotFoundException("Falta la semilla histórica del Coro.",source);
string dir=Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),"bosque-recuperar-pantano-"+Guid.NewGuid().ToString("N"))).FullName;
File.Copy(source,Path.Combine(dir,"entrada.json"));
string seed=Path.Combine(dir,"entrada.json"), slot=Path.Combine(dir,"guardado.json");
var db=AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
var binding=BindingFlags.Instance|BindingFlags.NonPublic;
var type=typeof(SaveSystem).GetNestedType("SaveData",BindingFlags.NonPublic);
var capture=typeof(SaveSystem).GetMethod("Capture",binding);
var campaign=typeof(SaveSystem).GetField("fileName",binding);
var standalone=typeof(SaveSystem).GetField("standaloneFile",binding);
if(!db || type==null || capture==null || campaign==null || standalone==null) throw new Exception("Falta el esquema de guardado.");
object Read(string path)=>JsonUtility.FromJson(File.ReadAllText(path),type);
T Get<T>(object data,string key)=>(T)type.GetField(key).GetValue(data);
var expected=Read(seed);
var old=Get<Vector3>(expected,"position");
if(old.y>-1000 || Get<int>(expected,"hearts")!=2 || Get<string>(expected,"scene")!="PantanoOlvido") throw new Exception("Semilla incorrecta.");
void Log(string msg)=>File.AppendAllText(Path.Combine(dir,"recorrido.txt"),msg+"\n");
void Need(bool condition,string msg) { if(!condition) throw new Exception(msg); }
IEnumerable<string> Entries(object data,string key,string values)
{
    var keys=Get<List<string>>(data,key);
    if(values==null) return keys.OrderBy(k=>k,StringComparer.Ordinal);
    var pairs=Get<IList>(data,values);
    Need(pairs.Count==keys.Count,"Conteos incompatibles en "+key);
    return keys.Select((k,i)=>k+"="+pairs[i]).Where((k,i)=>key!="valueKeys" || keys[i]!="recorrido/tiempo").OrderBy(k=>k,StringComparer.Ordinal);
}
void Story(object data)
{
    foreach(var key in new[]{"consumed","flags","unreadPlaces","unreadEvidence"})
        Need(Entries(expected,key,null).SequenceEqual(Entries(data,key,null)), "Cambió "+key);
    foreach(var pair in new[]{new[]{"itemIds","itemCounts"},new[]{"placeNames","placeNotes"},new[]{"evidenceIds","evidenceWhere"},new[]{"valueKeys","values"}})
        Need(Entries(expected,pair[0],pair[1]).SequenceEqual(Entries(data,pair[0],pair[1])),"Cambió "+pair[0]);
    foreach(var key in new[]{"objective","layout","scene"})
        Need(Get<string>(data,key)==Get<string>(expected,key),"Cambió "+key);
    Need(Get<int>(data,"hearts")==2,"Cambió la salud de dos corazones.");
}
int phase=0;
UnityEngine.Events.UnityAction<Scene,LoadSceneMode> load=null;
Action<PlayModeStateChange> exit=null;
void Finish(){ SceneManager.sceneLoaded-=load;EditorApplication.playModeStateChanged-=exit; }
IEnumerator Test(SaveSystem save)
{
    yield return null;
    var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var cc=cat.GetComponent<CharacterController>();
    var health=cat.GetComponent<Health>();
    var reader=cat.GetComponent<PlayerInputReader>();
    var swamp=UnityEngine.Object.FindAnyObjectByType<SwampInvestigation>();
    var refuge=GameObject.Find("Tablas secas del refugio");
    Need(refuge && swamp && cc && health && reader,"Faltan gato, salud o referencias del Pantano.");
    var terrace=new Vector3(-3.2f,.91f,20.35f);
    bool Solid(Vector3 p)
    {
        if(float.IsNaN(p.y)||float.IsInfinity(p.y)||p.y<-.20f) return false;
        return Physics.RaycastAll(p+Vector3.up*.18f,Vector3.down,.42f,~0,QueryTriggerInteraction.Ignore)
            .Any(h=>!h.collider.transform.IsChildOf(cat.transform) && h.normal.y>.65f);
    }
    bool Safe(Vector3 p)=>Solid(p) && (Vector3.Distance(p,terrace)<1.15f || Vector3.Distance(p,refuge.transform.position)<1.15f);
    float deadline=Time.realtimeSinceStartup+8f;
    while(!(Safe(cat.transform.position)&&cc.isGrounded&&reader.IsGameplay&&!cat.IsLocked) && Time.realtimeSinceStartup<deadline) yield return null;
    Need(Safe(cat.transform.position)&&cc.isGrounded&&reader.IsGameplay&&!cat.IsLocked,"El gato no recuperó el control en centro del Coro o refugio: "+cat.transform.position);
    Need(health.Current==2 && swamp.Companion && swamp.Companion.gameObject.activeInHierarchy,"Salud o presencia de Timo incorrectas.");
    Story(capture.Invoke(save,new object[]{"Comprobar estado"}));
    Log("OK · fase "+phase+" · "+cat.transform.position.ToString("F3")+"; suelo firme, dos corazones, Timo presente, lector, aguja, inventario, cuaderno y estado de campaña idénticos");
    if(phase==2)
    {
        Log("FIN · Recuperación de partida y caída artificial con recarga verificadas");
        Finish();
        yield break;
    }
    string label=phase==0?"Recuperación histórica":"Guardado al caer";
    int count=save.SavesWritten, initial=count;
    void InspectDisk()
    {
        int writes=save.SavesWritten;
        Need(writes-count<=1 && writes>=count,"Más de una escritura entre muestras; no se puede certificar su posición.");
        if(File.Exists(slot))
        {
            var disk=Read(slot);
            var pos=Get<Vector3>(disk,"position");
            Need(Safe(pos),"Posición sin suelo firme en disco, fotograma "+Time.frameCount+": "+pos.ToString("F3"));
            if(writes!=count)
            {
                Story(disk);
                Log("Escritura "+writes+" · frame "+Time.frameCount+" · "+Get<string>(disk,"label")+" · "+pos.ToString("F3"));
            }
        }
        else Need(writes==count,"Se contó una escritura sin archivo.");
        count=writes;
    }
    if(phase==1)
    {
        InspectDisk();
        var below=cat.transform.position;
        below.y=-18f;
        cat.Teleport(below,cat.transform.rotation);
        Need(cat.transform.position.y< -10,"La caída artificial no llegó bajo el piso.");
        Log("Inyección · fotograma "+Time.frameCount+" Y="+cat.transform.position.y.ToString("F3"));
    }
    save.RequestSave(label);
    InspectDisk(); // Incluye la escritura síncrona anterior al primer yield.
    deadline=Time.realtimeSinceStartup+7f;
    do
    {
        yield return null;
        InspectDisk();
    } while(Time.realtimeSinceStartup<deadline && (!Safe(cat.transform.position)||!cc.isGrounded||save.SavePending || (phase==0 && save.SavesWritten==initial)));
    Need(Safe(cat.transform.position)&&cc.isGrounded&&!save.SavePending,"El gato o el guardado quedaron pendientes tras la recuperación.");
    if(phase==1 && save.SavesWritten==initial)
    {
        Log("La petición en el vacío se rechazó; se comprueba guardado normal sobre suelo firme.");
        label="Tras recuperar el suelo";
        save.RequestSave(label);
        InspectDisk();
        deadline=Time.realtimeSinceStartup+5f;
        while(save.SavesWritten==initial && Time.realtimeSinceStartup<deadline){yield return null;InspectDisk();}
    }
    Need(save.SavesWritten>initial && save.LastLabel==label,"La ranura no registró la petición esperada.");
    Story(Read(slot));
    File.Copy(slot,Path.Combine(dir,"fase-"+phase+".json"));
    phase++;
    Need(save.Load(),"Falló la recarga de la ranura privada.");
}
IEnumerator Guard(SaveSystem save)
{
    var test=Test(save);
    while(true)
    {
        bool more;
        try{ more=test.MoveNext(); }
        catch(Exception e){ Log("FALLO · "+e);Finish();yield break; }
        if(!more) break;
        yield return test.Current;
    }
}
exit=state=>{if(state==PlayModeStateChange.ExitingPlayMode){Log("FALLO · Play interrumpido");Finish();}};
load=(scene,mode)=>{
    var saves=UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach(var save in saves){campaign.SetValue(save,slot);standalone.SetValue(save,slot);}
    if(saves.Length!=1 || saves[0].FilePath!=slot || scene.name!="PantanoOlvido"){Log("FALLO · Escena o ranura inesperada");EditorApplication.isPlaying=false;return;}
    saves[0].StartCoroutine(Guard(saves[0]));
};
try{
    SceneManager.sceneLoaded+=load;
    EditorApplication.playModeStateChanged+=exit;
    if(!SaveSystem.LoadFile(seed,"PantanoOlvido",db)) throw new Exception("No se pudo cargar la copia de la caída.");
}catch{Finish();throw;}
return dir;
