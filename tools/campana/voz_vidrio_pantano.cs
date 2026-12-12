// Con el turno de Unity reservado, iniciar Play en Inicio, sin pausar y con avance de fotogramas.
// Desde la raíz: unity command script eval --project-path "$(realpath ElBosque)" --caller plugin --skill unity-cli --file tools/campana/voz_vidrio_pantano.cs
// Devuelve una carpeta privada con recorrido.txt, vidrio.png y timo.png. Esperar FIN o FALLO y salir de Play.
// La semilla procede de R6. El ensayo sitúa al gato en los tres puntos de la raíz y vuelve exigible el aviso
// ambiental de Timo en el último. La lámpara, la cinemática, el HUD y la devolución del control son los del juego.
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
using UnityEngine.UIElements;
using ElBosque.UI;

if(!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name!="Inicio")
    throw new Exception("Iniciar desde Inicio en Play sin pausar.");
string historical=Path.GetFullPath(Path.Combine(Application.dataPath,"../../tools/campana/semillas/timo-en-caseta.json"));
if(!File.Exists(historical))throw new FileNotFoundException("Falta la partida de la caseta.",historical);
string dir=Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),"bosque-voz-vidrio-"+Guid.NewGuid().ToString("N"))).FullName;
string seed=Path.Combine(dir,"entrada.json"), slot=Path.Combine(dir,"guardado.json");
File.Copy(historical,seed);
var db=AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
var binding=BindingFlags.Instance|BindingFlags.NonPublic;
var campaign=typeof(SaveSystem).GetField("fileName",binding);
var standalone=typeof(SaveSystem).GetField("standaloneFile",binding);
if(!db || campaign==null || standalone==null || !File.Exists(seed)) throw new Exception("Faltan los datos de la prueba");
void Log(string msg)=>File.AppendAllText(Path.Combine(dir,"recorrido.txt"),msg+"\n");
void Need(bool condition,string msg){if(!condition)throw new Exception(msg);}
UnityEngine.Events.UnityAction<Scene,LoadSceneMode> load=null;
Action<PlayModeStateChange> exit=null;
void Finish(){ SceneManager.sceneLoaded-=load;EditorApplication.playModeStateChanged-=exit; }
IEnumerator Test(SaveSystem save)
{
    yield return null;
    var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var reader=cat.GetComponent<PlayerInputReader>();
    var swamp=UnityEngine.Object.FindAnyObjectByType<SwampInvestigation>();
    var root=UnityEngine.Object.FindAnyObjectByType<HudView>().Root;
    var toast=root.Q<Label>("toast");
    var until=Time.realtimeSinceStartup+6;
    while((!swamp.AtTheHut||!reader.IsGameplay||cat.IsLocked)&&Time.realtimeSinceStartup<until) yield return null;
    Need(swamp.AtTheHut && !SwampInvestigation.Has(SwampInvestigation.Echo) && !SwampInvestigation.Has(SwampInvestigation.TimoVoice),"La semilla aún debe tener pendientes ambas voces");
    var kind=typeof(SwampInvestigation);
    kind.GetMethod("RaiseLamp",binding).Invoke(swamp,null);
    string[] feet={"ForkFoot","ReturnFoot","GlassFoot"};
    for(int i=0;i<3;i++)
    {
        var point=(Vector3)kind.GetProperty(feet[i],binding).GetValue(swamp);
        if(i==2)
        {
            // Fija solamente el turno del aviso ambiente, para exponer la carrera en cada ejecución.
            kind.GetField("ambientVoiceAt",binding).SetValue(swamp,0f);
            kind.GetField("nextVoiceAtWindow",binding).SetValue(swamp,false);
            var previous=(Vector3)kind.GetProperty("ReturnFoot",binding).GetValue(swamp);
            point+=Vector3.ProjectOnPlane(previous-point,Vector3.up).normalized*.55f;
        }
        var floor=Physics.RaycastAll(new Vector3(point.x,.6f,point.z),Vector3.down,1f,~0,QueryTriggerInteraction.Ignore)
            .Where(h=>!h.collider.transform.IsChildOf(cat.transform)&&h.normal.y>.6f).OrderBy(h=>Mathf.Abs(h.point.y)).First();
        cat.Teleport(floor.point+Vector3.up*.025f,cat.transform.rotation);
        until=Time.realtimeSinceStartup+5f;
        bool Done()=>i<2?GameState.GetValue("pantano/raiz/nudos",0f)>=i+1:SwampInvestigation.Has(SwampInvestigation.Echo);
        while(!Done()&&Time.realtimeSinceStartup<until) yield return null;
        Need(Done(),"La luz no llegó a "+feet[i]);Log("OK · "+feet[i]);
    }
    bool Visible(VisualElement e)
    {
        for(;e!=null;e=e.parent)
            if(e.resolvedStyle.display==DisplayStyle.None || e.resolvedStyle.visibility!=Visibility.Visible || e.resolvedStyle.opacity<.05f) return false;
        return true;
    }
    bool conflict=false,glass=false,timo=false;
    float glassSeconds=0,timoSeconds=0;
    until=Time.realtimeSinceStartup+10f;
    while(Time.realtimeSinceStartup<until)
    {
        var overlay=root.Q("corto");
        var texts=overlay==null?new List<string>():overlay.Query<Label>().ToList().Where(l=>Visible(l)).Select(l=>l.text).ToList();
        bool first=texts.Contains("Desde el vidrio")&&texts.Contains("¿Escuchas?");
        bool second=texts.Contains("Timo")&&texts.Contains("Si me oyes pedir ayuda, mira primero si sigo a tu lado.");
        if(first||second)
        {
            bool other=Visible(toast)&&(toast.text.StartsWith("Timo ·")||toast.text.StartsWith("Ventana ·"));
            if(other&&!conflict) Log("Aviso ambiente superpuesto · "+toast.text);
            conflict|=other;
            if(first){glassSeconds+=Time.deltaTime;if(!glass && glassSeconds>.42f){ScreenCapture.CaptureScreenshot(Path.Combine(dir,"vidrio.png"));glass=true;}}
            if(second){timoSeconds+=Time.deltaTime;if(!timo && timoSeconds>.42f){ScreenCapture.CaptureScreenshot(Path.Combine(dir,"timo.png"));timo=true;}}
        }
        if(timo&&!Cutscene.AnyPlaying&&reader.IsGameplay) break;
        yield return null;
    }
    Log("Subtítulos leídos · vidrio="+glassSeconds.ToString("F2")+" s, Timo="+timoSeconds.ToString("F2")+" s");
    Need(glassSeconds>.5f&&timoSeconds>.7f&&!conflict,"Atribución simultánea o falta una de las dos réplicas.");
    Need(reader.IsGameplay&&!Cutscene.AnyPlaying,"El corto no devolvió el control.");
    // Cuando falta oír a Timo, la voz ambiente debe volver a estar disponible al terminar.
    until=Time.realtimeSinceStartup+11;
    while(!(Visible(toast)&&toast.text.StartsWith("Timo ·"))&&Time.realtimeSinceStartup<until)yield return null;
    Need(Visible(toast)&&toast.text.StartsWith("Timo ·"),"La voz presencial no se reanudó al terminar.");
    Log("FIN · Vidrio y Timo con subtítulos separados; voz presencial disponible después.");
    Finish();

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
    if(!SaveSystem.LoadFile(seed,"PantanoOlvido",db)) throw new Exception("No se pudo cargar la copia de la caseta.");
}catch{Finish();throw;}
return dir;
