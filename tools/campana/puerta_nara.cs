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
 var inter=cat.GetComponent<Interactor>();var cam=Camera.main;var director=cam.GetComponent<CameraDirector>();
 var puerta=room.GetComponentsInChildren<TowerStation>().Single(t=>t.PersistentId=="cumbres.torre.Exit.0");
 var destino=room.Find("De vuelta en el pórtico");
 Need(destino && save.FilePath==slot,"Falta el destino exterior o la ranura privada");
 yield return Wait(()=>director.IsCameraSafe && director.Target==CameraDirector.Mode.Ter && !cat.IsLocked,"No recuperó TER");
 var inicio=room.InverseTransformPoint(cat.transform.position);
 Need(Vector3.Distance(inicio,new Vector3(0,.015f,-2.4f))<.13f,"Semilla inesperada: "+inicio);
 var head=cat.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name.Equals("Head",StringComparison.OrdinalIgnoreCase));
 if(!head) head=cat.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name.Equals("Cabeza",StringComparison.OrdinalIgnoreCase));
 yield return Pantalla("00-desde-la-entrada");
 float fin=Time.realtimeSinceStartup+3;
 while(Time.realtimeSinceStartup<fin && (!object.ReferenceEquals(inter.Current,puerta)||Vector3.Dot(cat.transform.forward,-room.forward)<.65f)){
  var w=-room.forward;var stick=new Vector2(Vector3.Dot(w,cat.WorldDirection(Vector2.right)),Vector3.Dot(w,cat.WorldDirection(Vector2.up)));
  InputSystem.QueueStateEvent(pad,new GamepadState{leftStick=stick*.57f});yield return null;
 }
 InputSystem.QueueStateEvent(pad,new GamepadState());
 yield return Wait(()=>object.ReferenceEquals(inter.Current,puerta)&&inter.CurrentAvailability==Availability.Ready,"El tirador no recibió foco, actual="+inter.Current?.Prompt);
 Log("Foco · "+inter.Current.Prompt+" · gato="+room.InverseTransformPoint(cat.transform.position).ToString("F3"));
 IEnumerator Pantalla(string nombre){
  yield return new WaitForEndOfFrame();
  if(!nombre.StartsWith("03-")){
   var real=Camera.main;var tr=real.transform;
   var cabeza=head?head.position:cat.transform.position+Vector3.up*.5f;
   Log(nombre+" · cámara local="+room.InverseTransformPoint(tr.position).ToString("F3")+" · frente local="+room.InverseTransformDirection(tr.forward).ToString("F3")+
       " · giro mundo="+tr.rotation.eulerAngles.ToString("F2")+" · cabeza="+(head?head.name:"estimación a 0,5 m")+" local="+room.InverseTransformPoint(cabeza).ToString("F3")+
       " · cabeza viewport="+real.WorldToViewportPoint(cabeza).ToString("F3")+" · distancia="+Vector3.Distance(tr.position,cabeza).ToString("F3"));
  }
  var img=ScreenCapture.CaptureScreenshotAsTexture();
  try{File.WriteAllBytes(Path.Combine(dir,nombre+".png"),img.EncodeToPNG());}finally{UnityEngine.Object.Destroy(img);}
 }
 yield return Pantalla("01-foco-juego");
 yield return new WaitForSecondsRealtime(.45f);
 yield return Pantalla("01-foco-estable");
 var aux=new GameObject("Contraplano de revisión");var c=aux.AddComponent<Camera>();var rt=RenderTexture.GetTemporary(1440,810,24);
 var activo=RenderTexture.active;Texture2D foto=null;
 try{
  c.CopyFrom(cam);c.enabled=false;c.orthographic=false;c.ResetProjectionMatrix();c.fieldOfView=50;c.aspect=16f/9f;c.targetTexture=rt;c.nearClipPlane=.04f;
  c.transform.position=room.TransformPoint(new Vector3(.30f,1.53f,.99f));c.transform.LookAt(room.TransformPoint(new Vector3(0,1.50f,-3f)),room.up);
  var request=new RenderPipeline.StandardRequest{destination=rt};Need(RenderPipeline.SupportsRenderRequest(c,request),"No se admite el contraplano");
  RenderPipeline.SubmitRenderRequest(c,request);
  RenderTexture.active=rt;foto=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);foto.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);foto.Apply();File.WriteAllBytes(Path.Combine(dir,"02-contraplano-dirigido.png"),foto.EncodeToPNG());
  Log("Contraplano dirigido · cámara local="+room.InverseTransformPoint(c.transform.position)+" · orientación="+room.InverseTransformDirection(c.transform.forward));
 }finally{if(foto)UnityEngine.Object.Destroy(foto);RenderTexture.active=activo;c.targetTexture=null;RenderTexture.ReleaseTemporary(rt);UnityEngine.Object.Destroy(aux);}
 var panel=room.GetComponentsInChildren<MeshFilter>().SingleOrDefault(f=>f.sharedMesh && f.sharedMesh.name=="PuertaDeLaCampanera" && f.TryGetComponent<MeshRenderer>(out var r) && r.enabled);
 if(panel){
  // Cobertura ortogonal del frente por la geometría realmente cargada. Las caras
  // de los muros laterales y del fondo norte de la misma malla quedan excluidas.
  const int nx=160,ny=60;var cubierto=new bool[nx*ny];
  using(var datos=MeshUtility.AcquireReadOnlyMeshData(panel.sharedMesh)){
   var md=datos[0];using var v=new NativeArray<Vector3>(md.vertexCount,Allocator.Temp);md.GetVertices(v);
   var m=room.worldToLocalMatrix*panel.transform.localToWorldMatrix;
   var puntos=new Vector3[v.Length];for(int i=0;i<v.Length;i++)puntos[i]=m.MultiplyPoint3x4(v[i]);
   for(int k=0;k<md.subMeshCount;k++){
    using var ix=new NativeArray<int>(md.GetSubMesh(k).indexCount,Allocator.Temp);md.GetIndices(ix,k);
    for(int j=0;j+2<ix.Length;j+=3){
     var a=puntos[ix[j]];var b=puntos[ix[j+1]];var e=puntos[ix[j+2]];
     if(Mathf.Max(a.z,b.z,e.z)>-2.65f || Mathf.Min(a.z,b.z,e.z)<-3.35f)continue;
     float den=(b.y-e.y)*(a.x-e.x)+(e.x-b.x)*(a.y-e.y);if(Mathf.Abs(den)<.0000001f)continue;
     int i0=Mathf.Clamp(Mathf.FloorToInt((Mathf.Min(a.x,b.x,e.x)+4)*20),0,nx-1),i1=Mathf.Clamp(Mathf.CeilToInt((Mathf.Max(a.x,b.x,e.x)+4)*20),0,nx-1);
     int j0=Mathf.Clamp(Mathf.FloorToInt(Mathf.Min(a.y,b.y,e.y)*20),0,ny-1),j1=Mathf.Clamp(Mathf.CeilToInt(Mathf.Max(a.y,b.y,e.y)*20),0,ny-1);
     for(int y=j0;y<=j1;y++)for(int x=i0;x<=i1;x++){
      float u=(x+.5f)/20f-4f-e.x,h=(y+.5f)/20f-e.y;
      float s=((b.y-e.y)*u+(e.x-b.x)*h)/den,t=((e.y-a.y)*u+(a.x-e.x)*h)/den;
      if(s>=-.00001f&&t>=-.00001f&&s+t<=1.00001f)cubierto[y*nx+x]=true;
     }
    }
   }
  }
  int faltan=cubierto.Count(v=>!v);Check(faltan==0,"Carpintería z≈−3 · "+(cubierto.Length-faltan)+"/"+cubierto.Length+" muestras cubiertas (paso 5 cm)");
 }else Check(false,"PuertaDeLaCampanera visible");
 InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.South));yield return null;yield return null;
 InputSystem.QueueStateEvent(pad,new GamepadState());
 yield return Wait(()=>Vector3.ProjectOnPlane(cat.transform.position-destino.position,Vector3.up).magnitude<.25f && !cat.IsLocked && director.IsCameraSafe && director.FadeAlpha<.01f,"El picaporte no devolvió el control en el pórtico",12);
 Log("Salida · mundo="+cat.transform.position.ToString("F3")+" destino="+destino.position.ToString("F3")+" modo="+director.Target);
 yield return Pantalla("03-portico-exterior-juego");
 Finish((modo=="despues" && defects>0?"FALLO":"FIN")+" · foco, carpintería y salida · defectos="+defects);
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
