using System;
using System.Linq;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEngine;
using UnityEditor;
using Unity.Collections;

var source=AssetDatabase.LoadAllAssetsAtPath("Assets/_Project/Art/Models/Valdara_Kit.fbx").OfType<Mesh>()
    .Where(m=>!m.isReadable && m.subMeshCount>1).OrderByDescending(m=>m.name.Contains("Arbol")).First();
var type=Type.GetType("ElBosque.EditorTools.GeometriaOcultacionBuild, ElBosque.Editor",true);
var copy=(Mesh)type.GetMethod("QueryMesh",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[]{source});
var a=new GameObject("Ensayo de geometría original");
var b=new GameObject("Ensayo de geometría de consulta");
try {
    using var entrada=MeshUtility.AcquireReadOnlyMeshData(source);
    var src=entrada[0];
    using var positions=new NativeArray<Vector3>(src.vertexCount,Allocator.Temp);
    src.GetVertices(positions);
    bool vertices=copy.vertices.SequenceEqual(positions.ToArray());
    bool indices=src.subMeshCount==copy.subMeshCount;
    var counts=new System.Collections.Generic.List<int>();
    for(int s=0;s<src.subMeshCount;s++) {
        var sm=src.GetSubMesh(s);
        using var sourceIndices=new NativeArray<int>(sm.indexCount,Allocator.Temp);
        src.GetIndices(sourceIndices,s,true);
        indices &= copy.GetTopology(s)==sm.topology && copy.GetIndices(s).SequenceEqual(sourceIndices.ToArray());
        counts.Add(sm.indexCount);
    }
    a.transform.position=new Vector3(900,0,900);
    b.transform.position=new Vector3(950,0,900);
    var original=a.AddComponent<MeshCollider>(); original.sharedMesh=source;
    var consulta=b.AddComponent<MeshCollider>(); consulta.sharedMesh=copy;
    Physics.SyncTransforms();
    int hits=0,miss=0,discrepancias=0;
    var bounds=source.bounds;
    for(int x=0;x<15;x++) for(int y=0;y<15;y++) {
        var from=bounds.center+new Vector3(bounds.size.x*(x-7)/13, bounds.size.y*(y-7)/13, -bounds.extents.z-2);
        var h1=original.Raycast(new Ray(a.transform.position+from,Vector3.forward),out var r1,bounds.size.z+4);
        var h2=consulta.Raycast(new Ray(b.transform.position+from,Vector3.forward),out var r2,bounds.size.z+4);
        if(h1)hits++;else miss++;
        if(h1!=h2 || h1 && (r1.triangleIndex!=r2.triangleIndex || Mathf.Abs(r1.distance-r2.distance)>.001f))discrepancias++;
    }
    var salida=(string)AppDomain.CurrentDomain.GetData("salidaOcultacion");
    var row=string.Join("\t",source.name,source.isReadable,copy.isReadable,src.vertexCount,vertices,string.Join(",",counts),indices,hits,miss,discrepancias);
    File.WriteAllText(Path.Combine(salida,"malla-player.tsv"),"malla\toriginal_legible\tcopia_legible\tvertices\tposiciones_identicas\tindices_por_submalla\tindices_y_topologia_identicos\timpactos\tlibres\tdiferencias_fisicas\n"+row+"\n");
    return vertices && indices && hits>0 && miss>0 && discrepancias==0 ? "malla verificada" : "discrepancia "+row;
} finally {
    UnityEngine.Object.DestroyImmediate(a);
    UnityEngine.Object.DestroyImmediate(b);
    UnityEngine.Object.DestroyImmediate(copy);
}
