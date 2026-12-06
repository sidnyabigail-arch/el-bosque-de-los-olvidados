// Código de prueba para unity command script eval dentro de una toma de tools/luz/lib.sh.
using System;
using System.IO;
using System.Linq;
using UnityEngine;
using ElBosque.Cameras;
using ElBosque.Rendering;
var ca=Camera.main;
var cat=UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
var dir=ca.GetComponent<CameraDirector>();
var fa=ca.GetComponent<OcclusionFader>();
string caso=(string)AppDomain.CurrentDomain.GetData("casoO");
bool arbol=caso.StartsWith("arbol");
var muro=arbol ? UnityEngine.Object.FindObjectsByType<IsoOccluder>().OrderBy(g=>(g.transform.position-new Vector3(13.60f,0,7.20f)).sqrMagnitude).First() : GameObject.Find("Casa de prueba/Muros traseros").GetComponent<IsoOccluder>();
var outdir=(string)AppDomain.CurrentDomain.GetData("salidaOcultacion");
var t=new System.Text.StringBuilder("fotograma\tescala\topacidad_muro\topacidad_copa\toculto\n");
var data=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.ScriptableRendererData>("Assets/Settings/PC_Renderer.asset");
var ao=data.rendererFeatures.First(f=>f.name=="ScreenSpaceAmbientOcclusion");
bool prevAO=ao.isActive, prevD=FocusBlurSettings.Enabled;
if(caso.Contains("sinD"))FocusBlurSettings.Enabled=false;
if(caso.Contains("sinAO"))ao.SetActive(false);
var orden=string.Join(" | ",data.rendererFeatures.Select(e=>e.name));
var formas=typeof(OcclusionFader).GetField("shapes",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
var prep=((System.Collections.IDictionary)formas.GetValue(fa)).Count;
var dom=AppDomain.CurrentDomain;int frame=-1,last=-1;
var previo=Time.timeScale;var cap=Time.captureDeltaTime;var calidad=GhostFeature.Quality;
var cpos=ca.transform.position;var crot=ca.transform.rotation;var modo=ca.orthographic;var size=ca.orthographicSize;
var catpos=cat.transform.position;var catrot=cat.transform.rotation;var activo=dir.enabled;
dir.enabled=false;GhostFeature.Quality=GhostFeature.QualityLevel.High;
cat.Teleport(arbol ? new Vector3(16.70f,.03f,9.76f) : new Vector3(-6,0,2.0f),Quaternion.Euler(0,210,0));
ca.orthographic=true;ca.orthographicSize=arbol ? 3.5f : 2.8f;ca.transform.rotation=arbol ? Quaternion.Euler(35,45,0) : Quaternion.Euler(13,180,0);
ca.transform.position=cat.transform.position+Vector3.up*.45f-ca.transform.forward*(arbol ? 40f : 9f);
Time.captureDeltaTime=1f/60f;
var cb=(UnityEngine.Events.UnityAction)null;
void Fin(string estado){
 Application.onBeforeRender-=cb;
 Vector3 posDurante=cat.transform.position;
 if(caso.Contains("sinAO"))ao.SetActive(prevAO);
 FocusBlurSettings.Enabled=prevD;
 muro.SetHidden(false);Time.timeScale=previo;Time.captureDeltaTime=cap;GhostFeature.Quality=calidad;
 dir.enabled=activo;ca.orthographic=modo;ca.orthographicSize=size;ca.transform.SetPositionAndRotation(cpos,crot);
 cat.Teleport(catpos,catrot);
 File.WriteAllText(Path.Combine(outdir,"muro.tsv"),t.ToString());
 File.WriteAllText(Path.Combine(outdir,"pases.txt"),orden+"\nmallas precalentadas "+prep+"\ngrupo "+muro.name+" pos="+muro.transform.position+" gato="+posDurante+"\n");
 dom.SetData("luzEstado",estado);dom.SetData("luzTomaCb",null);
}
cb=()=>{
 try{
 if(last==Time.frameCount)return;last=Time.frameCount;frame++;
 fa.Tick(frame>=30 && frame<64);
 if(frame==30){Time.timeScale=0;}
 if(frame==35){Time.timeScale=1;}

 if(frame>=29){
 t.AppendLine(FormattableString.Invariant($"{frame}\t{Time.timeScale:F2}\t{muro.OpacityOfBody:F4}\t{muro.OpacityOfCrown:F4}\t{muro.IsHidden}"));
 if(new[]{29,34,36,39,43,51,62,70,85}.Contains(frame))
  ScreenCapture.CaptureScreenshot(Path.Combine(outdir,$"muro-{frame:D2}.png"));
 }
 if(frame==94)Fin("fin 1");
 }catch(Exception ex){Fin("error "+ex.ToString());}
};
Application.onBeforeRender+=cb;dom.SetData("luzTomaCb",cb);dom.SetData("luzEstado","muro");return "programada";
