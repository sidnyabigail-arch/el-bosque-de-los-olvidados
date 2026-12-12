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
using ElBosque.Weather;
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
var clock=typeof(ClimaRegional).GetField("edad",binding);
var depth=typeof(ClimaRegional).GetField("deposito",binding);
if(!db||campaign==null||standalone==null||clock==null||depth==null||File.Exists(slot))throw new InvalidOperationException("Ranura o campos de clima incompatibles.");
float oldSpeed=Time.timeScale;bool oldActive=ClimaRegional.Activo;var oldLevel=ClimaRegional.Nivel;
UnityEngine.Events.UnityAction<Scene,LoadSceneMode> load=null;
Action<PlayModeStateChange> exit=null;
bool finished=false;
void Log(string s)=>File.AppendAllText(Path.Combine(dir,"recorrido.txt"),s+"\n");
void Need(bool b,string s){if(!b)throw new InvalidOperationException(s);}
void Finish(string msg){
 if(finished)return;finished=true;Time.timeScale=oldSpeed;ClimaRegional.Activo=oldActive;ClimaRegional.Nivel=oldLevel;
 SceneManager.sceneLoaded-=load;EditorApplication.playModeStateChanged-=exit;Log(msg);
}
IEnumerator Wait(Func<bool> ok,string why,float seconds=8){
 float until=Time.realtimeSinceStartup+seconds;
 while(!ok() && Time.realtimeSinceStartup<until)yield return null;
 Need(ok(),why);
}
IEnumerator Run(SaveSystem save){
 yield return null;
 var clima=UnityEngine.Object.FindAnyObjectByType<ClimaRegional>();
 var cam=Camera.main;var director=cam.GetComponent<CameraDirector>();var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
 Need(save.FilePath==slot && clima && ClimaRegional.TieneClima(clima.gameObject.scene),"Falta la copia privada o el clima real");
 ClimaRegional.Nivel=CalidadClima.Alta;ClimaRegional.Activo=true;
 yield return Wait(()=>clima.CartaDeAlturas && clima.transform.Find("Copos al viento"),"No se inicializó Cumbres");
 var copos=clima.transform.Find("Copos al viento").GetComponent<MeshRenderer>();
 float Edad()=>(float)clock.GetValue(clima);
 float Deposito()=>(float)depth.GetValue(clima);
 float Escarcha()=>Shader.GetGlobalFloat("_ElBosqueNieveEnFlores");
 bool nuevo=modo=="despues";
 void Estado(string etiqueta){
  var ajuste=copos.sharedMaterial.GetVector("_Ajuste");
  Log(etiqueta+" · Activo="+ClimaRegional.Activo+" calidad="+ClimaRegional.Nivel+" copos="+copos.enabled+
    " edad="+Edad().ToString("F2")+" depósito="+Deposito().ToString("F4")+" escarcha="+Escarcha().ToString("F4")+
    " _Ajuste="+ajuste.ToString("F3")+" zona="+director.Zone?.ZoneId+" modo="+director.Target+
    " gato="+cat.transform.position.ToString("F3")+" cámara="+cam.transform.position.ToString("F3"));
 }
 IEnumerator GamePic(string name){
  yield return new WaitForEndOfFrame();
  var img=ScreenCapture.CaptureScreenshotAsTexture();
  try{File.WriteAllBytes(Path.Combine(dir,name+".png"),img.EncodeToPNG());}finally{UnityEngine.Object.Destroy(img);}
 }
 yield return Wait(()=>copos.enabled && copos.sharedMaterial.GetVector("_Ajuste").x>.99f,"No hay emisión de nieve exterior");
 var terreno=clima.transform.Find("Nieve depositada en la senda y las terrazas").GetComponent<MeshRenderer>();
 ClimaRegional.Activo=false;yield return null;yield return null;
 Need(!copos.enabled && !terreno.enabled && Escarcha()==0,"Clima apagado dejó copos o depósito visible");
 if(modo=="despues")Need(!Shader.GetGlobalTexture("_ElBosqueAlturasNevadas") && Shader.GetGlobalVector("_ElBosqueRectNieve")==Vector4.zero,"Clima apagado dejó la carta global publicada");
 Estado("Exterior apagado");yield return GamePic("01-jugador-apagado");
 ClimaRegional.Activo=true;
 Time.timeScale=4f;
 yield return Wait(()=>Deposito()>.985f && copos.enabled,"No se alcanzó la acumulación natural",150);
 Time.timeScale=oldSpeed;
 yield return new WaitForSeconds(.3f);
 var climateVec=copos.sharedMaterial.GetVector("_Ajuste");
 Need(climateVec.x==1 && climateVec.y>0 && terreno.enabled && Mathf.Abs(terreno.sharedMaterial.GetFloat("_Deposito")-Deposito())<.002f &&
     Mathf.Abs(Escarcha()-Deposito())<.002f,"Divergencia de intensidad, manto y depósito global");
 var rect=ClimaRegional.RectanguloCarta(true);
 if(nuevo)Need(Shader.GetGlobalTexture("_ElBosqueAlturasNevadas")==clima.CartaDeAlturas &&
    Vector4.Distance(rect,Shader.GetGlobalVector("_ElBosqueRectNieve"))<.0001f,"Falta la misma carta de cubierta que usa el clima");
 Estado("Exterior con nieve");yield return GamePic("02-jugador-nevado");
 var meshRenderers=UnityEngine.Object.FindObjectsByType<MeshRenderer>();
 var tejado=meshRenderers.Single(r=>r.name=="Espadana_Baja" && r.sharedMaterials.Any(m=>m&&m.name.StartsWith("Teja")));
 var taller=meshRenderers.Single(r=>r.name=="Torre_De_Nara" && r.sharedMaterials.Any(m=>m&&m.name.StartsWith("TalTeja")));
 var pino=meshRenderers.Where(r=>r.name.StartsWith("Pino_Joven") && r.bounds.center.x<65 && r.sharedMaterials.Any(m=>m&&m.name.StartsWith("Acicula")))
     .OrderBy(r=>Vector3.Distance(r.bounds.center,cat.transform.position)).First();
 Bounds Forma(MeshRenderer r,bool esPino){
  var mesh=r.GetComponent<MeshFilter>().sharedMesh;var materials=r.sharedMaterials;Bounds b=default;bool any=false;
  for(int i=0;i<Math.Min(mesh.subMeshCount,materials.Length);i++){
   if(!materials[i]||!(esPino?materials[i].name.StartsWith("Acicula"):(materials[i].name.StartsWith("Teja")||materials[i].name.StartsWith("TalTeja"))))continue;
   if(nuevo)Need(materials[i].IsKeywordEnabled("CUMBRES_NIEVE_ALTURA") &&
    materials[i].GetFloat("_PerfilDeNieve")== (esPino?2:1),"Material sin perfil: "+materials[i].name);
   var sub=mesh.GetSubMesh(i).bounds;
   for(int n=0;n<8;n++){
    var point=r.transform.TransformPoint(sub.center+Vector3.Scale(sub.extents,new Vector3((n&1)==0?-1:1,(n&2)==0?-1:1,(n&4)==0?-1:1)));
    if(!any){b=new Bounds(point,Vector3.zero);any=true;}else b.Encapsulate(point);
   }
  }
  Need(any,"No se encontró el pigmento");return b.size.sqrMagnitude>.02f? b:r.bounds;
 }
 Color32[] FotoCerca(Camera c,RenderTexture rt,string file){
  var request=new RenderPipeline.StandardRequest{destination=rt};
  Need(RenderPipeline.SupportsRenderRequest(c,request),"La canalización no admite la cámara de prueba");
  RenderPipeline.SubmitRenderRequest(c,request);
  var prev=RenderTexture.active;var img=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);
  try{RenderTexture.active=rt;img.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);img.Apply();
    File.WriteAllBytes(Path.Combine(dir,file+".png"),img.EncodeToPNG());return img.GetPixels32();}
  finally{RenderTexture.active=prev;UnityEngine.Object.Destroy(img);}
 }
 var room=GameObject.Find("Estancia de la campanera y umbral exterior").transform;
 var balcon=room.GetComponentsInChildren<MeshRenderer>().Where(r=>(r.name.StartsWith("Pino_Joven") || r.name.StartsWith("Pino_De_Risco")) &&
    r.sharedMaterials.Any(m=>m&&m.name.StartsWith("Acicula"))).ToArray();
 Need(balcon.Length==7,"Se esperaban siete pinos en el exterior del mirador, hay "+balcon.Length);
 var mirador=balcon.OrderBy(r=>Vector3.Distance(r.bounds.center,room.TransformPoint(new Vector3(15.9f,0,0)))).First();
 foreach(var target in new[]{tejado,taller,pino,mirador}){
  bool arbol=target==pino||target==mirador;string nombre=target==taller?"tejado-taller":target==mirador?"pino-mirador":arbol?"pino":"tejado";var bounds=Forma(target,arbol);
  var aux=new GameObject("Vista de ensayo "+nombre);var c=aux.AddComponent<Camera>();
  var rt=RenderTexture.GetTemporary(900,600,24);
  var oldRect=Shader.GetGlobalVector("_ElBosqueRectNieve");
  try{
   c.CopyFrom(cam);c.enabled=false;c.orthographic=true;c.aspect=1.5f;c.targetTexture=rt;c.nearClipPlane=.05f;
   c.orthographicSize=Mathf.Max(.8f,Mathf.Max(bounds.extents.y,bounds.extents.magnitude*.71f)*1.12f);
   var direction=new Vector3(.30f,.58f,-1f).normalized;
   c.transform.position=bounds.center+direction*(bounds.extents.magnitude*2.4f+2f);c.transform.LookAt(bounds.center);
   // Dos pases síncronos con la misma cámara, cielo, viento y fotograma; se aísla la
   // máscara de cubiertas desplazando momentáneamente el rectángulo del ensayo.
   Shader.SetGlobalVector("_ElBosqueRectNieve",Vector4.zero);
   var a=FotoCerca(c,rt,"03-"+nombre+"-sin-capa");
   Shader.SetGlobalVector("_ElBosqueRectNieve",oldRect);
   var b=FotoCerca(c,rt,"04-"+nombre+"-con-capa");int cambio=0,claros=0;
   for(int i=0;i<a.Length;i++){
    int delta=(b[i].r+b[i].g+b[i].b)-(a[i].r+a[i].g+a[i].b);
    if(Math.Abs(delta)>24)cambio++; if(delta>24)claros++;
   }
   Log(nombre+" · "+target.name+" centro="+bounds.center.ToString("F3")+" tamaño="+bounds.size.ToString("F3")+
       " cámara="+c.transform.position.ToString("F3")+" cambio="+cambio+"/"+a.Length+" más claros="+claros);
   if(nuevo)Need(claros>a.Length*.002f,"No se distingue el depósito en "+nombre);
  }finally{Shader.SetGlobalVector("_ElBosqueRectNieve",oldRect);c.targetTexture=null;RenderTexture.ReleaseTemporary(rt);UnityEngine.Object.Destroy(aux);}
 }
 IEnumerator Zona(string z,float localX,bool fuera){
  cat.Teleport(room.TransformPoint(new Vector3(localX,.04f,0)),room.rotation);
  yield return new WaitForSeconds(.65f);Estado(z);
  if(nuevo)Need(copos.enabled==fuera,"Copos incorrectos en "+z);
  Need(Deposito()>.98f && Edad()>70,"La entrada en "+z+" reinició el depósito");
 }
 yield return Zona("Vestíbulo",0,false);
 // Objeto de inspección exclusivo de la prueba: el director entra en INS por su API pública.
 var muestra=new GameObject("Lectura de nieve exclusiva del ensayo");
 try{
  muestra.transform.position=cat.transform.position;
  var detalle=new GameObject("Detalle").transform;detalle.SetParent(muestra.transform,false);detalle.localPosition=new Vector3(0,.65f,.8f);
  var ins=muestra.AddComponent<InspectionPoint>();ins.ConfigureInterior("ensayo.nieve.interior","Lectura","Nieve","Ensayo de cámara bajo techo",muestra.transform,detalle);
  yield return Wait(()=>director.IsCameraSafe && director.CanInspect && !cat.IsLocked,"La cámara TER no quedó disponible antes de INS",18);
  Need(director.RequestInspection(ins),"La estancia no permitió iniciar INS");
  yield return Wait(()=>director.ActiveInspection==ins,"No se alcanzó INS");
  Estado("INS bajo techo");if(nuevo)Need(!copos.enabled,"INS mostró copos interiores");director.CloseInspection();
  yield return Wait(()=>director.IsCameraSafe&&!director.ActiveInspection,"INS no devolvió el control");
 }finally{UnityEngine.Object.Destroy(muestra);}
 yield return Zona("Galería",8,false);
 bool anterior=director.CinematicActive;
 try{director.CinematicActive=true;yield return null;yield return null;Estado("Corto bajo techo");if(nuevo)Need(!copos.enabled,"El corto interior mostró copos");}
 finally{director.CinematicActive=anterior;}
 yield return Zona("Mirador exterior",15.9f,true);
 ClimaRegional.Activo=false;yield return null;yield return null;Need(!copos.enabled && Escarcha()==0,"No se apagó al salir");
 ClimaRegional.Activo=true;yield return null;yield return null;Estado("Mirador reactivado");
 Need(copos.enabled && Escarcha()>.98f,"No se reanudó la nevada con su depósito");
 Finish("FIN · "+modo+" · exterior, tejado, pino, INS, corto y mirador comprobados");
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
