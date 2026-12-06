using System;
using System.IO;
using UnityEngine;
using ElBosque.Cameras;

var cam=Camera.main;
var fader=cam.GetComponent<OcclusionFader>();
var target=(Transform)new UnityEditor.SerializedObject(fader).FindProperty("target").objectReferenceValue;
var old=target.position;var oldC=cam.transform.position;var oldR=cam.transform.rotation;bool ortho=cam.orthographic;
bool backfaces=Physics.queriesHitBackfaces;
var report=new System.Text.StringBuilder("descarte\tgiro\toculto\tqueriesHitBackfaces\n");
try{
 target.position=new Vector3(500,1,500);
 cam.transform.SetPositionAndRotation(target.position+new Vector3(0,.45f,-6),Quaternion.identity);cam.orthographic=true;
 foreach(int cull in new[]{0,2}){
  var quad=GameObject.CreatePrimitive(PrimitiveType.Quad);
  UnityEngine.Object.DestroyImmediate(quad.GetComponent<Collider>());
  quad.transform.localScale=new Vector3(2,2,1);
  quad.transform.position=target.position+new Vector3(0,.45f,-2);
  var mat=new Material(Shader.Find("ElBosque/Dibujo"));
  mat.SetFloat("_Cull",cull);quad.GetComponent<MeshRenderer>().sharedMaterial=mat;
  var group=quad.AddComponent<IsoOccluder>();
  try{
   foreach(int degrees in new[]{0,180}){
    quad.transform.rotation=Quaternion.Euler(0,degrees,0);
    fader.Tick(false);fader.Tick(true);
    report.AppendLine($"{cull}\t{degrees}\t{(group.IsHidden?1:0)}\t{Physics.queriesHitBackfaces}");
   }
  }finally{UnityEngine.Object.DestroyImmediate(quad);UnityEngine.Object.DestroyImmediate(mat);}
 }
}finally{target.position=old;cam.transform.SetPositionAndRotation(oldC,oldR);cam.orthographic=ortho;fader.Tick(false);}
File.WriteAllText(Path.Combine((string)System.AppDomain.CurrentDomain.GetData("salidaOcultacion"),"dos-caras.tsv"),report.ToString());
return "dos caras medidas";
