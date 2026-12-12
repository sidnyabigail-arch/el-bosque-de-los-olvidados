using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Regiones.Cumbres;
using ElBosque.Dialogue;
using ElBosque.Weather;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

const string dir="__TOMA_CUMBRES__", modo="__MODO_CUMBRES__";
if(!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name!="Inicio" ||
    UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include).Length!=0)
    throw new InvalidOperationException("Arrancar desde Inicio en Play sin partida cargada.");
var db=AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
string slot=Path.Combine(dir,"guardado.json");
var binding=BindingFlags.NonPublic|BindingFlags.Instance;
var campaign=typeof(SaveSystem).GetField("fileName",binding);
var standalone=typeof(SaveSystem).GetField("standaloneFile",binding);
var pad=InputSystem.AddDevice<Gamepad>("EnsayoGaleria");
int defects=0;
bool originalActivo=ClimaRegional.Activo;var calidadOriginal=ClimaRegional.Nivel;
UnityEngine.Events.UnityAction<Scene,LoadSceneMode> load=null;
Action<PlayModeStateChange> exit=null;
bool finished=false;
void Log(string s)=>File.AppendAllText(Path.Combine(dir,"recorrido.txt"),s+"\n");
void Need(bool b,string s){if(!b)throw new InvalidOperationException(s);}
void Finish(string msg){
 if(finished)return;finished=true;if(pad.added)InputSystem.RemoveDevice(pad);ClimaRegional.Activo=originalActivo;ClimaRegional.Nivel=calidadOriginal;
 SceneManager.sceneLoaded-=load;EditorApplication.playModeStateChanged-=exit;Log(msg);
}
IEnumerator Wait(Func<bool> ok,string why,float seconds=8){
 float until=Time.realtimeSinceStartup+seconds;
 while(!ok() && Time.realtimeSinceStartup<until)yield return null;
 Need(ok(),why);
}
void Check(bool ok,string what){Log((ok?"OK · ":"DEFECTO · ")+what);if(!ok) defects++;}
IEnumerator Run(SaveSystem save){
 yield return null;yield return null;
 var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
 var room=UnityEngine.Object.FindAnyObjectByType<NaraTower>().transform;
 var cam=Camera.main; var director=cam.GetComponent<CameraDirector>();
 var reader=UnityEngine.Object.FindAnyObjectByType<PlayerInputReader>();
 var clima=UnityEngine.Object.FindAnyObjectByType<ClimaRegional>();
 var copos=clima.transform.Find("Copos al viento").GetComponent<MeshRenderer>();
 Need(save.FilePath==slot && GameState.HasFlag(NaraTower.Open),"Falta ranura privada o el portón está cerrado");
 ClimaRegional.Activo=true;ClimaRegional.Nivel=CalidadClima.Alta;
 yield return Wait(()=>director.IsCameraSafe && reader.IsGameplay && copos.enabled,"Mirador sin control estable o precipitación exterior");
 Vector3 Local()=>room.InverseTransformPoint(cat.transform.position);
 var inicio=Local();Need(Mathf.Abs(inicio.x-15.622f)<.12f,"Posición distinta del guardado exterior: "+inicio);
 bool teleport=false;Action marca=()=>teleport=true;
 cat.Teleported+=marca;
 try{
  string ruta=Path.Combine(dir,"pasos.tsv");
  File.WriteAllText(ruta,"tramo\ttiempo\tgatoLocal\tcamaraLocal\tfrenteCamara\tstickPedido\tstickLeido\tproyeccionLocal\tzona\tmodo\tcontexto\tbaseFijada\tcopos\tdistanciaRecorrida\n");
  IEnumerator Camina(string tramo,float meta){
   var origen=Local();int rumbo=meta>origen.x?1:-1;var anterior=origen;
   float acumulada=0,ultimoAvance=Time.realtimeSinceStartup,mejor=Mathf.Abs(meta-origen.x);
   float limite=Time.realtimeSinceStartup+80, anteriorRegistro=-1;
   int iso=0, interiorNieve=0, exteriorSeco=0, lectura=0, direccionCorrecta=0;
   float errorLateral=0;
   bool diagonalEnArco=false,diagonalEnMirador=false;
   while((meta-Local().x)*rumbo>.10f){
    var q=Local();
    // Dos pasos oblicuos suaves en el centro, a un máximo de 26 cm del eje.
    float centro=q.x<8 ? 4f : 12f;
    float t=(q.x-centro)/.80f;
    float curva=(float)Math.Tanh(t);
    float sentidoCurva=q.x<8 ? 1f : -1f;
    float zObjetivo=sentidoCurva*.26f*curva;
    float pendiente=sentidoCurva*.325f*(1f-curva*curva);
    float lateral=rumbo*pendiente+(zObjetivo-q.z)*1.8f;
    var objetivo=room.TransformDirection(new Vector3(rumbo,0,Mathf.Clamp(lateral,-.45f,.45f))).normalized;
    var stick=new Vector2(Vector3.Dot(objetivo,cat.WorldDirection(Vector2.right)),Vector3.Dot(objetivo,cat.WorldDirection(Vector2.up))).normalized*.83f;
    InputSystem.QueueStateEvent(pad,new GamepadState{leftStick=stick});
    yield return new WaitForEndOfFrame();
    q=Local();var movimiento=room.InverseTransformDirection(cat.WorldDirection(reader.Move));
    if((anterior.x-4f)*(q.x-4f)<=0 && Mathf.Abs(movimiento.z)>.10f && rumbo*movimiento.x>.4f)diagonalEnArco=true;
    if((anterior.x-12f)*(q.x-12f)<=0 && Mathf.Abs(movimiento.z)>.10f && rumbo*movimiento.x>.4f)diagonalEnMirador=true;
    acumulada+=Vector2.Distance(new Vector2(anterior.x,anterior.z),new Vector2(q.x,q.z));anterior=q;
    if(reader.Move.sqrMagnitude>.1f){lectura++;if(rumbo*movimiento.x>.4f)direccionCorrecta++;}
    if(director.Target==CameraDirector.Mode.Iso)iso++;
    if(q.x<11.96f && copos.enabled)interiorNieve++;
    if(q.x>12.04f && !copos.enabled)exteriorSeco++;
    errorLateral=Mathf.Max(errorLateral,Mathf.Abs(q.z));
    if(acumulada-anteriorRegistro>=.18f){
     File.AppendAllText(ruta,string.Join("\t",tramo,Time.time.ToString("F3"),q.ToString("F3"),room.InverseTransformPoint(cam.transform.position).ToString("F3"),room.InverseTransformDirection(cam.transform.forward).ToString("F3"),stick.ToString("F3"),reader.Move.ToString("F3"),movimiento.ToString("F3"),director.Zone?.ZoneId,director.Target,reader.Context,cat.IsBasisLatched,copos.enabled,acumulada.ToString("F2"))+"\n");
     anteriorRegistro=acumulada;
    }
    float restante=Mathf.Abs(meta-q.x);
    if(restante<mejor-.035f){mejor=restante;ultimoAvance=Time.realtimeSinceStartup;}
    Need(Time.realtimeSinceStartup<limite && Time.realtimeSinceStartup-ultimoAvance<5,"Paseo bloqueado en "+tramo+" a "+q+" · "+reader.Context+" · "+director.Zone?.ZoneId+" · stick leído="+reader.Move);
    Need(Mathf.Abs(q.z)<.75f && Mathf.Abs(q.y-origen.y)<.4f && !teleport,"Salida del corredor o reposición en "+q);
   }
   InputSystem.QueueStateEvent(pad,new GamepadState());
   yield return new WaitForSecondsRealtime(.55f);
   Log(tramo+" · origen="+origen+" llegada="+Local()+" metros="+acumulada.ToString("F2")+" desvío lateral máximo="+errorLateral.ToString("F3"));
   Check(diagonalEnArco && diagonalEnMirador,"Entrada oblicua proyectada en ambos umbrales · arco="+diagonalEnArco+" mirador="+diagonalEnMirador);
   Check(lectura>0 && direccionCorrecta>=.95f*lectura,"Stick leído y proyectado en rumbo "+direccionCorrecta+"/"+lectura);
   Check(iso==0 && interiorNieve==0 && exteriorSeco==0,"Fotogramas ISO="+iso+" copos dentro="+interiorNieve+" sin copos fuera="+exteriorSeco);
   Check(Mathf.Abs(meta-Local().x)<.5f && acumulada>=Mathf.Abs(meta-origen.x)-.25f,"Distancia física y llegada a "+tramo);
  }
  yield return Camina("mirador-a-casa",1.7f);
  Check(director.Zone?.ZoneId=="cumbres.Vestíbulo" && !copos.enabled,"Vestíbulo estable y cubierto");
  yield return Camina("casa-a-mirador",inicio.x);
  Check(director.Zone?.ZoneId=="cumbres.Mirador" && copos.enabled,"Mirador con copos y control recuperado");
  Need(!teleport,"El recorrido registró una reposición del gato");
  Finish((modo=="despues" && defects!=0?"FALLO":"FIN")+" · paseo físico · defectos="+defects);
 }finally{cat.Teleported-=marca;}
}
IEnumerator Guard(IEnumerator run){
 var stack=new Stack<IEnumerator>();stack.Push(run);
 while(stack.Count>0){
  bool more;object value=null;
  try{more=stack.Peek().MoveNext();if(more)value=stack.Peek().Current;}
  catch(Exception ex){while(stack.Count>0)(stack.Pop() as IDisposable)?.Dispose();Finish("FALLO · "+ex);yield break;}
  if(!more){stack.Pop();continue;}if(value is IEnumerator nested)stack.Push(nested);else yield return value;
 }
}
exit=s=>{if(s==PlayModeStateChange.ExitingPlayMode)Finish("FALLO · Play interrumpido");};
load=(scene,how)=>{
 var saves=UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
 foreach(var save in saves){campaign.SetValue(save,slot);standalone.SetValue(save,slot);}
 if(scene.name!="CumbresEco" || saves.Length!=1 || saves[0].FilePath!=slot){Finish("FALLO · Escena o ranura inesperada");return;}
 saves[0].StartCoroutine(Guard(Run(saves[0])));
};
try{
 SceneManager.sceneLoaded+=load;EditorApplication.playModeStateChanged+=exit;
 if(!SaveSystem.LoadFile(Path.Combine(dir,"entrada.json"),"CumbresEco",db))throw new InvalidOperationException("Falló la carga privada");
}catch(Exception e){Finish("FALLO · "+e);throw;}
return dir;
