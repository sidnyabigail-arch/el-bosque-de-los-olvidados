using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using ElBosque.Cameras;
using ElBosque.Rendering;

var camera=Camera.main;
var fader=camera.GetComponent<OcclusionFader>();
var tree=UnityEngine.Object.FindObjectsByType<IsoOccluder>().OrderBy(g=>(g.transform.position-new Vector3(-3,0,-5)).sqrMagnitude).First();
var cat=UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
var detector=typeof(IsoOccluder).GetMethod("Advance",BindingFlags.NonPublic|BindingFlags.Instance);
// Parte de un estado sin transición incluso si el guardado situaba al gato bajo la copa.
fader.enabled=false;
fader.enabled=true;
var shaders=tree.GetComponentsInChildren<MeshRenderer>().SelectMany(r=>r.sharedMaterials).Select(m=>m.shader.name).ToArray();
var playerPos=cat.transform.position;
var oldRot=camera.transform.rotation;
var oldPos=camera.transform.position;
bool ortho=camera.orthographic;
try {
    cat.Teleport(new Vector3(-1.49f,.03f,-.96f),Quaternion.identity);
    camera.ResetProjectionMatrix();camera.orthographic=true;
    camera.transform.rotation=Quaternion.Euler(35,45,0);
    camera.transform.position=cat.transform.position+Vector3.up*.5f-camera.transform.forward*40;
    fader.Tick(true);
    detector.Invoke(tree,new object[]{.30f});
    var opacityBefore=tree.OpacityOfCrown;
    var faded=tree.GetComponentsInChildren<MeshRenderer>().SelectMany(r=>r.sharedMaterials).Select(m=>m.shader.name).ToArray();
    fader.enabled=false;
    // CameraDirector puede seguir llamando Tick aunque el MonoBehaviour esté desactivado.
    fader.Tick(true);
    var restored=tree.GetComponentsInChildren<MeshRenderer>().SelectMany(r=>r.sharedMaterials).Select(m=>m.shader.name).ToArray();
    bool ok=opacityBefore<.31f && !shaders.SequenceEqual(faded) && tree.OpacityOfCrown==1f && !tree.IsHidden && shaders.SequenceEqual(restored);
    var path=(string)AppDomain.CurrentDomain.GetData("salidaOcultacion");
    File.WriteAllText(Path.Combine(path,"desactivar.tsv"),"resultado\tantes\tcomponente_apagado\tdeteccion_tras_Tick\tmateriales_restituidos\n"+
        FormattableString.Invariant($"{ok}\t{opacityBefore:F3}\t{tree.OpacityOfCrown:F3}\t{tree.IsHidden}\t{shaders.SequenceEqual(restored)}\n"));
    return ok ? "desactivacion verificada" : "fallo en desactivacion";
} finally {
    fader.enabled=true;
    cat.Teleport(playerPos,Quaternion.identity);
    camera.transform.SetPositionAndRotation(oldPos,oldRot);camera.orthographic=ortho;
}
