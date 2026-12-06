using System;
using System.Linq;
using UnityEngine;
using ElBosque.Cameras;

// Pares adicionales pegados a la cara de un muro real. El barrido de 0,35 m
// reproduce aquí el cálculo anterior, incluso si ya se instaló el nuevo detector.
var cam=Camera.main;
var fader=cam.GetComponent<OcclusionFader>();
var target=(Transform)new UnityEditor.SerializedObject(fader).FindProperty("target").objectReferenceValue;
var groups=UnityEngine.Object.FindObjectsByType<IsoOccluder>().Where(g=>g.name=="Fachada y tejado" || g.name=="Muros traseros");
var method=typeof(UnityEditor.HandleUtility).GetMethod("IntersectRayMesh",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Public|System.Reflection.BindingFlags.Static);
var args=new object[4];
var sb=new System.Text.StringBuilder("grupo\tmuro\tx\ty\tz\tdistancia_m\ttriangulos_49\tantes\tdespues\n");
var camPos=cam.transform.position;var camRot=cam.transform.rotation;bool ortho=cam.orthographic;
var old=target.position;
try{
 cam.orthographic=true;cam.transform.rotation=Quaternion.Euler(35,45,0);
 var toward=-cam.transform.forward;
 foreach(var g in groups){
  var meshes=g.GetComponentsInChildren<MeshFilter>().Where(f=>f.sharedMesh && f.GetComponent<MeshRenderer>()).ToArray();
  foreach(var box in g.GetComponentsInChildren<BoxCollider>()){
   if(!box.name.StartsWith("Muro"))continue;
   bool xThin=box.size.x<box.size.z;
   var outward=xThin?box.transform.right:box.transform.forward;
   if(Vector3.Dot(outward,toward)<0)outward=-outward;
   var lateral=xThin?box.transform.forward:box.transform.right;
   var mid=box.bounds.center;
   var closest=box.ClosestPoint(mid+outward*20);
   float span=xThin?box.size.z*box.transform.lossyScale.z:box.size.x*box.transform.lossyScale.x;
   for(int k=-3;k<=3;k++){
    var p=closest+outward*.275f+lateral*(k*.13f*span);
    p.y=g.transform.position.y;
    target.position=p;cam.transform.position=p+Vector3.up*.45f+toward*40;
    fader.Tick(false);fader.Tick(true);
    var origin=p+Vector3.up*.45f;
    bool previous=Physics.SphereCastAll(origin,.35f,toward,60,-1,QueryTriggerInteraction.Ignore).Any(h=>h.collider.GetComponentInParent<IsoOccluder>()==g && g.DetectedBy(h.collider));
    int n=0;
    for(int y=-4;y<=4;y++)for(int x=-4;x<=4;x++){
      if(x*x+y*y>16)continue;
      var q=origin+cam.transform.right*x*.055f+Vector3.up*y*.09f;
      var ray=new Ray(q+toward*40,-toward);
      foreach(var mf in meshes){
       args[0]=ray;args[1]=mf.sharedMesh;args[2]=mf.transform.localToWorldMatrix;args[3]=default(RaycastHit);
       if((bool)method.Invoke(null,args) && ((RaycastHit)args[3]).distance<39.98f){n++;break;}
      }
    }
    sb.AppendLine(FormattableString.Invariant($"{g.name}\t{box.name}\t{p.x:F4}\t{p.y:F4}\t{p.z:F4}\t{Vector3.Distance(box.ClosestPoint(origin),origin):F4}\t{n}\t{(previous?1:0)}\t{(g.IsHidden?1:0)}"));
   }
  }
 }
 var selected=GameObject.Find("Muros traseros");
 var diag=new System.Text.StringBuilder("elegido=" + selected.transform.parent.name + " centro=" + selected.transform.position + "\n");
 var at=new Vector3(-6,0,4.4f);
 target.position=at;cam.transform.position=at+Vector3.up*.45f+toward*40;
 fader.Tick(false);fader.Tick(true);
 foreach(var g in groups.Where(g=>g.name=="Muros traseros")){
   int rays=0;var mfList=g.GetComponentsInChildren<MeshFilter>().Where(f=>f.sharedMesh && f.GetComponent<MeshRenderer>()).ToArray();
   var obs=new System.Text.StringBuilder();
   for(int y=-4;y<=4;y++) for(int x=-4;x<=4;x++){
     if(x*x+y*y>16)continue;
     var end=at+Vector3.up*(.45f+.09f*y)+cam.transform.right*(.055f*x);
     var ray=new Ray(end+toward*40,-toward);
     foreach(var mf in mfList){
       args[0]=ray;args[1]=mf.sharedMesh;args[2]=mf.transform.localToWorldMatrix;args[3]=default(RaycastHit);
       if((bool)method.Invoke(null,args) && ((RaycastHit)args[3]).distance<39.98f){rays++;break;}
     }
   }
   diag.AppendLine($"{g.transform.parent.name} · centro={g.transform.position} · fotograma ISO, 49 rayos={rays} · oculto={g.IsHidden}");
 }
 System.IO.File.WriteAllText(System.IO.Path.Combine((string)System.AppDomain.CurrentDomain.GetData("salidaOcultacion"),"P01-geometria.txt"),diag.ToString());
}finally{target.position=old;cam.transform.SetPositionAndRotation(camPos,camRot);cam.orthographic=ortho;fader.Tick(false);}
System.IO.File.WriteAllText(System.IO.Path.Combine((string)System.AppDomain.CurrentDomain.GetData("salidaOcultacion"),"contacto.tsv"),sb.ToString());
return "contacto comprobado";
