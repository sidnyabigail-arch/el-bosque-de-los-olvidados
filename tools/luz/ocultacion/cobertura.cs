using System;
using System.Linq;
// Se evalúa en Play, en Sandbox. La verdad sale de triángulos dibujados mediante el
// intersector del Editor. No pasa por colliders ni por el detector del juego.
var camera = UnityEngine.Camera.main;
var fader = camera.GetComponent<ElBosque.Cameras.OcclusionFader>();
var target = new UnityEditor.SerializedObject(fader).FindProperty("target").objectReferenceValue as UnityEngine.Transform;
var all = UnityEngine.Object.FindObjectsByType<ElBosque.Cameras.IsoOccluder>();
var groups = new[] {
    all.Where(o => o.name == "Fachada y tejado").OrderBy(o => (o.transform.position - new UnityEngine.Vector3(6.5f,0,16)).sqrMagnitude).First(),
    all.Where(o => o.name == "Muros traseros").OrderBy(o => (o.transform.position - new UnityEngine.Vector3(-6,0,2)).sqrMagnitude).First(),
    all.OrderBy(o => (o.transform.position - new UnityEngine.Vector3(-3,0,-5)).sqrMagnitude).First()
};
var method = typeof(UnityEditor.HandleUtility).GetMethod("IntersectRayMesh", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
var args = new object[4];
var tab = new System.Text.StringBuilder("grupo\tx\ty\tz\tmuestras\timpactos\tcobertura\toculto\n");
var oldPosition = target.position;
var oldCameraPosition = camera.transform.position;
var oldRotation = camera.transform.rotation;
bool oldProjection = camera.orthographic;
try {
 camera.orthographic = true;
 camera.transform.rotation = UnityEngine.Quaternion.Euler(35,45,0);
 var dir = -camera.transform.forward;
 foreach (var group in groups) {
    var meshes = group.GetComponentsInChildren<UnityEngine.MeshFilter>().Where(m => m.sharedMesh && m.GetComponent<UnityEngine.MeshRenderer>()).ToArray();
    var bounds = meshes[0].GetComponent<UnityEngine.MeshRenderer>().bounds;
    foreach(var mesh in meshes) bounds.Encapsulate(mesh.GetComponent<UnityEngine.MeshRenderer>().bounds);
    // Seis cruces diagonales sobre el contorno proyectado y las fachadas, del contacto al claro.
    for (int band=0; band<7; band++) for(int step=0;step<13;step++){
      var p = new UnityEngine.Vector3(bounds.center.x,group.transform.position.y,bounds.center.z);
      p += camera.transform.right * ((band-3)*bounds.extents.magnitude*0.29f);
      p += new UnityEngine.Vector3(dir.x,0,dir.z).normalized * ((step-6)*bounds.extents.magnitude*0.33f);
      target.position = p;
      camera.transform.position = p + UnityEngine.Vector3.up*.45f + dir*40;
      fader.Tick(false);
      fader.Tick(true);
      int hit=0, total=0;
      for(int j=-4;j<=4;j++) for(int i=-4;i<=4;i++){
        if(i*i+j*j>16) continue;
        var q = p + UnityEngine.Vector3.up*(0.45f+j*0.09f) + camera.transform.right*(i*.055f);
        var ray = new UnityEngine.Ray(q+dir*40, -dir);
        bool blocked=false;
        foreach(var mf in meshes){
           args[0]=ray; args[1]=mf.sharedMesh; args[2]=mf.transform.localToWorldMatrix; args[3]=default(UnityEngine.RaycastHit);
           if((bool)method.Invoke(null,args) && ((UnityEngine.RaycastHit)args[3]).distance < 39.98f){blocked=true;break;}
        }
        hit+=blocked?1:0;total++;
      }
      tab.AppendLine(FormattableString.Invariant($"{group.name}\t{p.x:F4}\t{p.y:F4}\t{p.z:F4}\t{total}\t{hit}\t{(double)hit/total:F4}\t{(group.IsHidden?1:0)}"));
    }
 }
} finally { fader.Tick(false); target.position=oldPosition; camera.transform.SetPositionAndRotation(oldCameraPosition, oldRotation);camera.orthographic=oldProjection; }
string destino = (string)AppDomain.CurrentDomain.GetData("salidaOcultacion");
System.IO.File.WriteAllText(System.IO.Path.Combine(destino, "cobertura.tmp"),tab.ToString());
return "ok "+groups.Length;
