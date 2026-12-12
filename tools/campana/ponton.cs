using System;
using System.IO;
using System.Reflection;
using ElBosque.Core;
using ElBosque.DevTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("El ensayo arranca desde Inicio, en Play y sin pausa.");
const string dir = "__TOMA_PONTON__";
if (UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include).Length != 0)
    throw new InvalidOperationException("Inicio ya tiene una ranura cargada.");
string slot = Path.Combine(dir, "guardado.json"), seed = Path.Combine(dir,"entrada.json");
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
var mode = BindingFlags.NonPublic | BindingFlags.Instance;
var campaign = typeof(SaveSystem).GetField("fileName", mode);
var local = typeof(SaveSystem).GetField("standaloneFile", mode);
if (!db || campaign == null || local == null || File.Exists(slot) || !File.Exists(seed))
    throw new InvalidOperationException("Falta la semilla o la ranura nueva.");
bool started=false, first=true, finished=false;
var deadline=EditorApplication.timeSinceStartup+115;
UnityEngine.Events.UnityAction<Scene,LoadSceneMode> loaded=null;
EditorApplication.CallbackFunction tick=null;
Action<PlayModeStateChange> play=null;
void Finish(bool ok,string detail)
{
    if(finished)return;
    finished=true;
    EditorApplication.update-=tick;
    EditorApplication.playModeStateChanged-=play;
    SceneManager.sceneLoaded-=loaded;
    File.WriteAllText(Path.Combine(dir,"resultado.txt"),(ok?"OK":"FALLO")+"\n"+detail+"\n");
    if(EditorApplication.isPlaying)EditorApplication.isPlaying=false;
}
loaded=(scene,how)=>{
    var saves=UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach(var save in saves){campaign.SetValue(save,slot);local.SetValue(save,slot);}
    if(saves.Length!=1 || saves[0].FilePath!=slot || scene.name!=(first?"AldeaSumergida":"Valdara"))
        {Finish(false,"Escena o ranura inesperada: "+scene.name);return;}
    if(first){first=false;FloodedJourneyTest.Run(dir,"ponton-regreso");started=true;}
};
tick=()=>{
    if(started && SandboxSelfTest.Finished)
    {
        var report=SandboxSelfTest.Report;
        var log=Path.Combine(dir,"recorrido.txt");
        bool ok=File.Exists(log) && !File.ReadAllText(log).Contains("FALLO ·") &&
            File.ReadAllText(log).Contains("OK · Mantener permite el regreso voluntario") &&
            SceneManager.GetActiveScene().name=="Valdara" && File.Exists(slot);
        Finish(ok,report);return;
    }
    if(EditorApplication.timeSinceStartup>deadline)Finish(false,"Se agotó el tiempo de la prueba");
};
play=s=>{if(s==PlayModeStateChange.ExitingPlayMode)Finish(false,"Play interrumpido");};
SceneManager.sceneLoaded+=loaded;
EditorApplication.update+=tick;
EditorApplication.playModeStateChanged+=play;
try { if(!SaveSystem.LoadFile(seed,"AldeaSumergida",db))Finish(false,"Falló la carga de la semilla"); }
catch(Exception e){Finish(false,e.ToString());}
return dir;
