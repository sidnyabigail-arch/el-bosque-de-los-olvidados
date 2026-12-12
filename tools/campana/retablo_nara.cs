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
using Unity.Collections;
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
int fase=0;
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
IEnumerator Run(SaveSystem save){
 yield return null;yield return null;
 var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
 var room=UnityEngine.Object.FindAnyObjectByType<NaraTower>().transform;
 var cam=Camera.main;var director=cam.GetComponent<CameraDirector>();
 bool instalado=fase==0; string nombre=instalado?"soporte":"banco";
 Need(GameState.HasFlag(NaraTower.Support)==instalado && !GameState.HasFlag("sendero.llave_instalada") && save.FilePath==slot,"Semilla ajena al estado solicitado");
 var tabs=new[]{"TablaOndas","TablaEspiral","TablaArcos"}.Select(k=>room.Find(k)).ToArray();
 Need(tabs.All(o=>o && o.gameObject.activeInHierarchy),"Falta una de las tres tablillas visibles");
 var objetivo=room.InverseTransformPoint(tabs[1].position);var final=new Vector3(objetivo.x,0,instalado?-.40f:.05f);
 Vector3 Local()=>room.InverseTransformPoint(cat.transform.position);
 IEnumerator Camina(Vector3 destino){
  float hasta=Time.realtimeSinceStartup+22;
  while(true){
   var delta=destino-Local();delta.y=0;if(delta.magnitude<.08f)break;
   Need(Time.realtimeSinceStartup<hasta,"No se pudo caminar a "+destino+" desde "+Local());
   Vector3 w=room.TransformDirection(delta.normalized);
   var stick=new Vector2(Vector3.Dot(w,cat.WorldDirection(Vector2.right)),Vector3.Dot(w,cat.WorldDirection(Vector2.up)))*Mathf.Lerp(.45f,.82f,Mathf.Clamp01(delta.magnitude));
   InputSystem.QueueStateEvent(pad,new GamepadState{leftStick=stick});yield return null;
  }
  InputSystem.QueueStateEvent(pad,new GamepadState());yield return new WaitForSeconds(.30f);
 }
 yield return Wait(()=>director.IsCameraSafe&&!cat.IsLocked,"No se recuperó TER en el taller");
 yield return Camina(new Vector3(Local().x,0,-.52f));yield return Camina(new Vector3(final.x,0,-.52f));yield return Camina(final);
 // Un paso corto hacia el muro deja al gato mirando a los encajes con la cámara de juego.
 for(int k=0;k<7;k++){
  var f=room.forward;var stick=new Vector2(Vector3.Dot(f,cat.WorldDirection(Vector2.right)),Vector3.Dot(f,cat.WorldDirection(Vector2.up)));
  InputSystem.QueueStateEvent(pad,new GamepadState{leftStick=stick*.65f});yield return null;
 }
 InputSystem.QueueStateEvent(pad,new GamepadState());yield return new WaitForSeconds(.55f);
 Need(director.Target==CameraDirector.Mode.Ter && director.Zone?.ZoneId=="cumbres.Vestíbulo","La toma normal no está en TER del taller");
 yield return new WaitForEndOfFrame();var pantalla=ScreenCapture.CaptureScreenshotAsTexture();
 try{File.WriteAllBytes(Path.Combine(dir,nombre+"-ter.png"),pantalla.EncodeToPNG());}finally{UnityEngine.Object.Destroy(pantalla);}
 Log(nombre+" · TER gato="+Local().ToString("F3")+" cámara="+room.InverseTransformPoint(cam.transform.position).ToString("F3")+" frente="+room.InverseTransformDirection(cam.transform.forward).ToString("F3"));
 foreach(var t in tabs){
  var mesh=t.GetComponent<MeshFilter>().sharedMesh;var mats=t.GetComponent<MeshRenderer>().sharedMaterials;
  int laton=Array.FindIndex(mats,m=>m && m.name.IndexOf("Latón",StringComparison.OrdinalIgnoreCase)>=0);
  int roble=Array.FindIndex(mats,m=>m && m.name.IndexOf("Roble",StringComparison.OrdinalIgnoreCase)>=0);
  Need(laton>=0&&roble>=0,t.name+" sin submallas de latón y roble");
  using(var datos=UnityEditor.MeshUtility.AcquireReadOnlyMeshData(mesh)){
   var md=datos[0];using var verts=new NativeArray<Vector3>(md.vertexCount,Allocator.Temp);md.GetVertices(verts);
   Vector3 Centro(int sub){
    using var ix=new NativeArray<int>(md.GetSubMesh(sub).indexCount,Allocator.Temp);md.GetIndices(ix,sub);
    var bounds=new Bounds(verts[ix[0]],Vector3.zero);for(int i=1;i<ix.Length;i++)bounds.Encapsulate(verts[ix[i]]);return bounds.center;
   }
   var ro=Centro(roble);var la=Centro(laton);var relieve=la-ro;
   // La cara grabada es el eje estrecho del espesor de roble (Z de la tablilla).
   Need(Mathf.Abs(relieve.z)>.005f,"No hay relieve frontal distinguible en "+t.name);
   var frente=t.TransformDirection(new Vector3(0,0,Mathf.Sign(relieve.z))).normalized;
   var centro=t.TransformPoint(la);var vista=cam.WorldToViewportPoint(centro);
   float dot=Vector3.Dot(frente,(cam.transform.position-centro).normalized);
   Log(nombre+" · "+t.name+" pos="+room.InverseTransformPoint(t.position).ToString("F3")+" normalSigno="+room.InverseTransformDirection(frente).ToString("F3")+" yaw="+t.eulerAngles.y+" relieveZ="+relieve.z+" dot="+dot+" viewport="+vista.ToString("F3"));
   Check(dot>.20f && vista.z>0 && vista.x>0 && vista.x<1 && vista.y>0 && vista.y<1,t.name+" muestra su cara grabada al encuadre TER de "+nombre);
  }
 }
 var aux=new GameObject("Detalle privado del retablo");var c=aux.AddComponent<Camera>();var rt=RenderTexture.GetTemporary(1250,650,24);
 var previo=RenderTexture.active;Texture2D foto=null;
 try{
  c.CopyFrom(cam);c.enabled=false;c.targetTexture=rt;c.aspect=1250f/650f;c.orthographic=true;c.orthographicSize=.82f;c.nearClipPlane=.025f;
  var foco=room.TransformPoint(new Vector3(objetivo.x,objetivo.y+.23f,objetivo.z));
  c.transform.position=foco-room.forward*1.14f+room.up*.07f;c.transform.LookAt(foco,room.up);
  var pedido=new RenderPipeline.StandardRequest{destination=rt};Need(RenderPipeline.SupportsRenderRequest(c,pedido),"URP no permite detalle");RenderPipeline.SubmitRenderRequest(c,pedido);
  RenderTexture.active=rt;foto=new Texture2D(1250,650,TextureFormat.RGB24,false);foto.ReadPixels(new Rect(0,0,1250,650),0,0);foto.Apply();File.WriteAllBytes(Path.Combine(dir,nombre+"-detalle.png"),foto.EncodeToPNG());
 }finally{if(foto)UnityEngine.Object.Destroy(foto);RenderTexture.active=previo;c.targetTexture=null;RenderTexture.ReleaseTemporary(rt);UnityEngine.Object.Destroy(aux);}
 if(instalado){fase=1;Need(SaveSystem.LoadFile(Path.Combine(dir,"banco.json"),"CumbresEco",db),"No cargó la segunda semilla");yield break;}
 Finish((modo=="despues" && defects>0?"FALLO":"FIN")+" · retablo · defectos="+defects);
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
 slot=Path.Combine(dir,fase==0?"privado-soporte.json":"privado-banco.json");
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
