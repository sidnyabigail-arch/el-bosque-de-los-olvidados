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
using ElBosque.Resonance;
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
int phase=0, defects=0;Vector3 saved=default;bool opened=false;
string control=Path.Combine(dir,"regreso-galeria.json");
UnityEngine.Events.UnityAction<Scene,LoadSceneMode> load=null;
Action<PlayModeStateChange> exit=null;
bool finished=false;
void Log(string s)=>File.AppendAllText(Path.Combine(dir,"recorrido.txt"),s+"\n");
void Need(bool b,string s){if(!b)throw new InvalidOperationException(s);}
void Finish(string msg){
 if(finished)return;finished=true;if(pad.added)InputSystem.RemoveDevice(pad);
 SceneManager.sceneLoaded-=load;EditorApplication.playModeStateChanged-=exit;Log(msg);
}
IEnumerator Wait(Func<bool> ok,string why,float seconds=8){
 float until=Time.realtimeSinceStartup+seconds;
 while(!ok() && Time.realtimeSinceStartup<until)yield return null;
 Need(ok(),why);
}
void Check(bool ok,string what){Log((ok?"OK · ":"DEFECTO · ")+what);if(!ok) defects++;}
IEnumerator Press(GamepadButton button){
 InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(button));
 yield return new WaitForSecondsRealtime(.09f);
 InputSystem.QueueStateEvent(pad,new GamepadState());
 yield return new WaitForSecondsRealtime(.12f);
}
IEnumerator Run(SaveSystem save){
 yield return null;yield return null;
 var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
 var tower=UnityEngine.Object.FindAnyObjectByType<NaraTower>();var room=tower.transform;
 var cam=Camera.main;var director=cam.GetComponent<CameraDirector>();
 var talk=UnityEngine.Object.FindAnyObjectByType<DialogueRunner>();
 var pulse=UnityEngine.Object.FindAnyObjectByType<ResonancePulse>();
 var interactor=UnityEngine.Object.FindAnyObjectByType<Interactor>();
 Need(save.FilePath==slot,"Ranura ajena");
 if(phase==1){
  yield return new WaitForSeconds(.9f);
  var pos=room.InverseTransformPoint(cat.transform.position);
  Check(Vector3.Distance(pos,saved)<.18f && GameState.HasFlag(NaraTower.Open)==opened &&
        director.Target==CameraDirector.Mode.Ter && director.IsCameraSafe && Vector3.Dot(cam.transform.forward,-room.right)>.75f,"Carga de galería · gato="+pos+" frenteCam="+room.InverseTransformDirection(cam.transform.forward)+" zona="+director.Zone?.ZoneId+" modo="+director.Target+" pacto="+GameState.HasFlag(NaraTower.Open));
  Finish((defects>0 && modo=="despues"?"FALLO":"FIN")+" · "+modo+" · defectos="+defects+" · consultar muestras.tsv");yield break;
 }
 Need(GameState.HasFlag(NaraTower.Farewell)&&!GameState.HasFlag(NaraTower.Open),"Semilla no corresponde al instante previo al pacto");
 var tsv=Path.Combine(dir,"muestras.tsv");
 var bounds=room.GetComponentsInChildren<BoxCollider>().Where(c=>c.name=="Espesor de la cantería")
   .Select(c=>c.bounds).Where(b=>{var q=room.InverseTransformPoint(b.center);return q.x>4 && q.x<12 && Mathf.Abs(q.z)<1.25f;}).ToArray();
 Need(bounds.Length==8,"No se localizaron las ocho secciones reales de cantería");
 var norte=bounds.Where(b=>room.InverseTransformPoint(b.center).z>0).ToArray();
 var sur=bounds.Where(b=>room.InverseTransformPoint(b.center).z<0).ToArray();
 Need(norte.Length==4&&sur.Length==4,"La cantería no cubre las dos paredes");
 // Proyectar los extremos contra el eje local de NaraTower. Los muros están alineados
 // a sus ejes en esta escena; no se confunde la cara cercana con el centro del bloque.
 bool Cruza(Vector3 point){
  var local=room.InverseTransformPoint(point);
  foreach(var lado in bounds){
   var centro=room.InverseTransformPoint(lado.center);
   var min=room.InverseTransformPoint(lado.min);var max=room.InverseTransformPoint(lado.max);
   if(local.x<Mathf.Min(min.x,max.x)||local.x>Mathf.Max(min.x,max.x))continue;
   float limite=centro.z>0?Mathf.Min(min.z,max.z):Mathf.Max(min.z,max.z);
   if(centro.z>0?local.z>limite+.004f:local.z<limite-.004f)return true;
  }
  return false;
 }
 File.WriteAllText(tsv,"sentido\tx\tgatoLocal\tfrenteLocal\tcamLocal\tzona\tmodo\tsegura\tisoEnMuestra\tcaraAlRumbo\tpared\tfrenteCam\tpeorCam\tpulsoHabilitado\n");
 IEnumerator Visit(float x,int direction,bool record){
  var world=room.TransformPoint(new Vector3(x,.04f,0));var heading=direction*room.right;
  cat.Teleport(world,Quaternion.LookRotation(heading,room.up));
  bool iso=false,wall=false;Vector3 peor=Vector3.zero;float until=Time.time+.24f;
  do {
   yield return new WaitForEndOfFrame();
   iso|=director.Target==CameraDirector.Mode.Iso;
   var posCam=cam.transform.position;
   if(Cruza(posCam)){wall=true;peor=room.InverseTransformPoint(posCam);}
  }while(Time.time<until);
  if(!record)yield break;
  var eye=room.InverseTransformPoint(cam.transform.position);
  var face=room.InverseTransformDirection(cat.transform.forward);
  bool towards=Vector3.Dot(heading,cat.transform.forward)>.85f;
  var actual=room.InverseTransformPoint(cat.transform.position);
  var mirada=room.InverseTransformDirection(cam.transform.forward);
  bool galeria=x>=4.25f && x<=11.75f;
  bool malEncuadre=galeria && director.IsCameraSafe && (direction*mirada.x<.75f||!director.AllowTerResonance);
  File.AppendAllText(tsv,string.Join("\t",direction,x.ToString("F2"),actual.ToString("F3"),face.ToString("F3"),eye.ToString("F3"),director.Zone?.ZoneId,director.Target,director.IsCameraSafe,iso,towards,wall,mirada.ToString("F3"),peor.ToString("F3"),director.AllowTerResonance)+"\n");
  if(iso||director.Target!=CameraDirector.Mode.Ter||wall||!towards||malEncuadre||Mathf.Abs(actual.x-x)>.2f)
   Check(false,"Muestra "+direction+" x="+x+" ISO="+iso+" muro="+wall+" posición al cruzarlo="+peor+" frenteCam="+mirada+" pulso="+director.AllowTerResonance+" real="+actual);
  if(x==5.25f||x==9||x==13){
   var shot=ScreenCapture.CaptureScreenshotAsTexture();try{File.WriteAllBytes(Path.Combine(dir,(direction>0?"ida":"vuelta")+"-"+x+".png"),shot.EncodeToPNG());}finally{UnityEngine.Object.Destroy(shot);}
  }
 }
 void Use(TowerAction action,int i=0){
  var station=room.GetComponentsInChildren<TowerStation>(true).Single(v=>v.PersistentId=="cumbres.torre."+action+"."+i);
  var ready=station.GetAvailability(interactor,out string hint);
  Check(ready==Availability.Ready,action+" "+i+" "+ready+" "+hint);if(ready==Availability.Ready)station.Interact(interactor);
 }
 IEnumerator Lines(){
  for(int i=0;i<45 && talk.IsRunning;i++)yield return Press(talk.ShowingChoices?GamepadButton.East:GamepadButton.South);
  Need(!talk.IsRunning,"No se pudo cerrar el diálogo con el mando");
 }
 yield return Visit(0,1,false);yield return new WaitForSeconds(1.2f);
 for(int k=0;k<=64;k++){
  float x=k*.25f;yield return Visit(x,1,true);
  if(talk.IsRunning)yield return Lines();
  if(k==33 || k==35 || k==38 || k==41 || k==44) yield return Wait(()=>director.CanInspect,"No se recuperó la interacción de la cámara",6);
  if(k==33)Use(TowerAction.Key);
  if(k==35||k==38||k==41)Use(TowerAction.Socket,k==35?0:k==38?1:2);
  if(k==44){
   Use(TowerAction.Bell);yield return new WaitForSeconds(.8f);
   int before=pulse.PulsesFired;yield return Press(GamepadButton.North);yield return new WaitForSeconds(2.2f);
   opened=GameState.HasFlag(NaraTower.Open);
   Check(pulse.PulsesFired>before && opened,"Campanilla en galería · pulso "+before+"→"+pulse.PulsesFired+" · pacto="+opened+" · modo="+director.Target);
   if(!opened)Log("El muestreo más allá del cierre es geométrico. No demuestra que se pudiera cruzar.");
  }
 }
 for(int k=64;k>=0;k--){
  yield return Visit(k*.25f,-1,true);
  if(talk.IsRunning)yield return Lines();
  if(k!=35)continue;
  saved=room.InverseTransformPoint(cat.transform.position);
  const string label="Ensayo privado en la galería de Nara";save.RequestSave(label);
  yield return Wait(()=>!save.SavePending && save.LastLabel==label && File.Exists(slot),"No se escribió el guardado de vuelta",12);
  File.Copy(slot,control);
 }
 phase=1;Need(SaveSystem.LoadFile(control,"CumbresEco",db),"No se pudo cargar el guardado de la galería");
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
