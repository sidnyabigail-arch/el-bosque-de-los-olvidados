using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using ElBosque.Rendering;

// Tira y comparación A/B en el mismo encuadre. Se envuelve con toma() de lib.sh.
var camera=Camera.main;
var cat=UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
var director=UnityEngine.Object.FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
var fader=camera.GetComponent<ElBosque.Cameras.OcclusionFader>();
var groups=UnityEngine.Object.FindObjectsByType<ElBosque.Cameras.IsoOccluder>();
var tree=groups.OrderBy(g=>(g.transform.position-new Vector3(-3,0,-5)).sqrMagnitude).First();
var scene=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
var path=(string)AppDomain.CurrentDomain.GetData("salidaOcultacion");
Directory.CreateDirectory(path);
var temporal=(string)AppDomain.CurrentDomain.GetData("cuadrosOcultacion") ?? path;
var setting=GhostFeature.Quality;
string oldMode=director.Target.ToString();
cat.Teleport(new Vector3(-1.49f,.03f,-.96f),Quaternion.identity);
var tsv=new System.Text.StringBuilder("fotograma\topacidad_madera\topacidad_copa\toculto\tmateriales\n");
var perf=new List<string>();
var moving=(List<ElBosque.Cameras.IsoOccluder>)typeof(GhostFeature).GetField("Moving",System.Reflection.BindingFlags.Static|System.Reflection.BindingFlags.NonPublic).GetValue(null);
var frozen=new List<ElBosque.Cameras.IsoOccluder>();
var fdata=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.Universal.ScriptableRendererData>("Assets/Settings/PC_Renderer.asset");
var feature=fdata.rendererFeatures.OfType<GhostFeature>().First();
bool oldFeature=feature.isActive;
var savedMode=camera.orthographic;
var savedSize=camera.orthographicSize;
var savedPosition=camera.transform.position;
var savedRotation=camera.transform.rotation;
int phase=0, count=0, pair=0;
var samples=new List<float>();
var draws=new List<int>();
var cpuSamples=new List<double>();
var nAlloc=0L;
var gpuData=new List<double>();
UnityEngine.Profiling.Recorder recDepth=null,recColor=null;
bool oldRecDepth=false,oldRecColor=false;
var frames=new[]{0,4,8,12,16,22,28,34,40,45};
int last=-1;
var domain=AppDomain.CurrentDomain;
int settle=0;
var cb = (UnityEngine.Events.UnityAction)null;
void Finish(string why){
  Application.onBeforeRender-=cb;
  Time.captureDeltaTime=0;
  foreach(var o in frozen) if(o && !moving.Contains(o)) moving.Add(o);
  feature.SetActive(oldFeature);
  if(recDepth!=null && recDepth.isValid)recDepth.enabled=oldRecDepth;
  if(recColor!=null && recColor.isValid)recColor.enabled=oldRecColor;
  GhostFeature.Quality=setting;
  camera.orthographic=savedMode;
  camera.orthographicSize=savedSize;
  director.enabled=true;
  File.WriteAllText(Path.Combine(path,"transicion.tsv"),tsv.ToString());
  File.WriteAllLines(Path.Combine(path,"coste.tsv"),perf);
  domain.SetData("luzEstado",why);domain.SetData("luzTomaCb",null);
}
cb=()=> {
 try {
 if(last==Time.frameCount)return;last=Time.frameCount;
 if(phase==0) {
  if(++settle<30)return;
  // Mantiene el modo de cámara ISO y el gato inmóvil durante las dos partes.
  director.enabled=false;
  camera.ResetProjectionMatrix();
  camera.orthographic=true;camera.orthographicSize=4.75f;
  camera.transform.rotation=Quaternion.Euler(35,45,0);
  camera.transform.position=cat.transform.position+Vector3.up*.5f-camera.transform.forward*40f;
  GhostFeature.Quality=GhostFeature.QualityLevel.Off;
  fader.Tick(false);
  Time.captureDeltaTime=1f/60f;
  if(settle<65)return;
  phase=1;count=0;
 }
 if(phase==1){
  if(count==1)GhostFeature.Quality=GhostFeature.QualityLevel.High;
  if(count==23)GhostFeature.Quality=GhostFeature.QualityLevel.Off;
  fader.Tick(true);
  var rdr=tree.GetComponentsInChildren<MeshRenderer>();
  var mats=string.Join(",",rdr.SelectMany(r=>r.sharedMaterials).Select(m=>m.shader.name).Distinct());
  tsv.AppendLine(FormattableString.Invariant($"{count}\t{tree.OpacityOfBody:F4}\t{tree.OpacityOfCrown:F4}\t{tree.IsHidden}\t{mats}"));
  if(Array.IndexOf(frames,count)>=0)ScreenCapture.CaptureScreenshot(Path.Combine(temporal,$"transicion-{count:00}.png"));
  if(++count<55)return;
  Time.captureDeltaTime=0f;
  phase=2;pair=0;count=0;
  recDepth=UnityEngine.Profiling.Recorder.Get("Fantasmas · superficie visible");
  recColor=UnityEngine.Profiling.Recorder.Get("Fantasmas · color uniforme");
  if(recDepth!=null && recDepth.isValid){oldRecDepth=recDepth.enabled;recDepth.enabled=true;}
  if(recColor!=null && recColor.isValid){oldRecColor=recColor.enabled;recColor.enabled=true;}
  perf.Add("bloque\tfantasmas\tfotogramas\tmediana_ms\tp95_ms\tdrawcalls\tCPU_detector_ms\tGC_detector_B\tGPU_pases_ms\tmuestras_GPU");
 }
 if(phase==2){
  // Control con los mismos materiales y las mismas sombras, omitiendo solo los dos pases de color/profundidad.
  GhostFeature.Quality=GhostFeature.QualityLevel.High;
  fader.Tick(true);
  bool on=pair==0 || pair==3 || pair==4;
  if(count==0){samples.Clear();draws.Clear();cpuSamples.Clear();gpuData.Clear();nAlloc=0;}
  if(count==30) {
     if(on){ foreach(var o in frozen) if(o && !moving.Contains(o)) moving.Add(o); frozen.Clear(); }
     else if(moving.Count>0){frozen.AddRange(moving); moving.Clear();}
  }
  if(count==15 || count==0)domain.SetData("luzEstado","coste "+pair+"/6");
  if(count>35 && count<156){
    samples.Add(Time.unscaledDeltaTime*1000f);
    if(recDepth!=null && recDepth.isValid && recColor!=null && recColor.isValid && recDepth.gpuElapsedNanoseconds>0 && recColor.gpuElapsedNanoseconds>0)
      gpuData.Add((recDepth.gpuElapsedNanoseconds+recColor.gpuElapsedNanoseconds)*.000001);
    draws.Add(UnityEditor.UnityStats.drawCalls);
    long before=GC.GetAllocatedBytesForCurrentThread();
    long stamp=System.Diagnostics.Stopwatch.GetTimestamp();
    for(int k=0;k<4;k++)fader.Tick(true);
    double ms=(System.Diagnostics.Stopwatch.GetTimestamp()-stamp)*250.0/System.Diagnostics.Stopwatch.Frequency;
    nAlloc+=GC.GetAllocatedBytesForCurrentThread()-before;
    cpuSamples.Add(ms);
  }
  // El grupo sigue a la misma opacidad. Con la lista vacía no se encolan los
  // dos pases en RenderGraph; no se borra ni la profundidad privada.
  if(++count>=156){
    samples.Sort();draws.Sort();cpuSamples.Sort();gpuData.Sort();
    perf.Add(FormattableString.Invariant($"{pair}\t{on}\t{samples.Count}\t{samples[60]:F3}\t{samples[114]:F3}\t{draws[60]}\t{cpuSamples[60]:F5}\t{nAlloc}\t{(gpuData.Count>0?gpuData[gpuData.Count/2]:double.NaN):F4}\t{gpuData.Count}"));
    if(++pair==6){ Finish("fin 1");return; }
    count=0;
  }
 }
 }catch(Exception ex){Finish("error "+ex.Message);}
};
Application.onBeforeRender+=cb;domain.SetData("luzTomaCb",cb);domain.SetData("luzEstado","tira");
return "programada";
