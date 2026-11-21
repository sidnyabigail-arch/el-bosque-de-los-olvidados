using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        struct SubPool
        {
            public Vector3 center;
            public Vector2 radius;
            public float yaw, strength;
            public SubPool(int px,int py,float h,float rx,float rz,float degrees,float alpha)
            {
                center=SubPixel(px,py,h);radius=new Vector2(rx,rz);yaw=degrees;strength=alpha;
            }
        }
        static void SubPaintedLight(Transform world)
        {
            var floor=Group("Rebotes de los faroles y sombra de contacto",world);
            var amber=new List<SubPool>{
                new SubPool(690,749,0,2.2f,1.8f,-10,1),new SubPool(477,759,0,2.65f,1.3f,-11,.93f),
                new SubPool(250,806,0,2.25f,1.25f,-32,.95f),new SubPool(1040,321,1.4f,1.90f,1.65f,0,.85f),
                new SubPool(1151,551,2.4f,1.75f,1.4f,11,.85f),new SubPool(1331,542,2.4f,3.6f,2.2f,-12,.77f),
                new SubPool(1377,168,3.6f,1.2f,1.1f,0,.83f),new SubPool(314,383,1.4f,1.42f,1.2f,-15,.66f),
                new SubPool(625,226,2.7f,1.26f,.96f,10,.55f)
            };
            var contact=new List<SubPool>{
                new SubPool(606,792,0,1.62f,.57f,-12,.77f),new SubPool(680,815,0,1.06f,.39f,-14,.8f),
                new SubPool(876,763,0,1.92f,1.78f,0,.65f),new SubPool(468,748,0,2.08f,1.1f,-18,.7f),
                new SubPool(1131,548,2.4f,1.32f,.64f,22,.85f),new SubPool(1276,531,2.4f,.67f,.60f,10,.88f),
                new SubPool(1410,543,2.4f,.62f,.56f,-9,.86f),new SubPool(1043,307,1.4f,2.75f,.78f,3,.63f),
                new SubPool(334,546,.55f,1.55f,.64f,5,.80f),new SubPool(602,745,0,.76f,.58f,-3,.9f)
            };
            SubLightMesh(floor,"Sombra de los apoyos",contact,new Color(.14f,.094f,.17f,.40f),BlendMode.OneMinusSrcAlpha);
            SubLightMesh(floor,"Luz de miel en las losas",amber,new Color(1f,.63f,.28f,.26f),BlendMode.One);
        }
        static void SubLightMesh(Transform root,string id,List<SubPool> stamps,Color tint,BlendMode destination)
        {
            var points=new List<Vector3>();var uvs=new List<Vector2>();
            var colors=new List<Color32>();var tris=new List<int>();
            var hits=new RaycastHit[24];
            const int cells=14;
            foreach(var stamp in stamps)
            {
                int start=points.Count;
                var valid=new bool[(cells+1)*(cells+1)];
                var rotation=Quaternion.Euler(0,stamp.yaw,0);
                for(int j=0;j<=cells;j++)for(int i=0;i<=cells;i++)
                {
                    var uv=new Vector2(i*2f/cells-1,j*2f/cells-1);
                    var p=stamp.center+rotation*new Vector3(uv.x*stamp.radius.x,0,uv.y*stamp.radius.y);
                    int count=Physics.RaycastNonAlloc(p+Vector3.up*.19f,Vector3.down,hits,.37f,~0,QueryTriggerInteraction.Ignore);
                    float best=-99;
                    for(int k=0;k<count;k++)
                    {
                        var hit=hits[k];
                        if(hit.normal.y>.94f && hit.collider.name.EndsWith(" - suelo"))
                            best=Mathf.Max(best,hit.point.y);
                    }
                    valid[j*(cells+1)+i]=best>-90;
                    points.Add(new Vector3(p.x,(best>-90?best:p.y)+.018f,p.z));uvs.Add(uv);
                    colors.Add(new Color(1,1,1,stamp.strength));
                }
                for(int j=0;j<cells;j++)for(int i=0;i<cells;i++)
                {
                    int a=j*(cells+1)+i,b=a+1,c=b+cells+1,d=a+cells+1;
                    if(valid[a] && valid[b] && valid[c]){tris.Add(start+a);tris.Add(start+c);tris.Add(start+b);}
                    if(valid[a] && valid[c] && valid[d]){tris.Add(start+a);tris.Add(start+d);tris.Add(start+c);}
                }
            }
            var mesh=new Mesh{name=id};mesh.SetVertices(points);mesh.SetUVs(0,uvs);mesh.SetColors(colors);mesh.SetTriangles(tris,0);
            string path=SubMeshes+"/"+id+".asset";var saved=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(!saved){saved=mesh;AssetDatabase.CreateAsset(mesh,path);}
            else{EditorUtility.CopySerialized(mesh,saved);EditorUtility.SetDirty(saved);Object.DestroyImmediate(mesh);}
            string matPath=SubMaterials+"/"+id+".mat";var mat=AssetDatabase.LoadAssetAtPath<Material>(matPath);
            if(!mat){mat=new Material(Shader.Find("ElBosque/Subbosque/Luz en losas"));AssetDatabase.CreateAsset(mat,matPath);}
            mat.SetColor("_Tint",tint);mat.SetFloat("_Dst",(float)destination);mat.renderQueue=destination==BlendMode.One?2821:2820;
            EditorUtility.SetDirty(mat);
            var go=Group(id,root).gameObject;go.AddComponent<MeshFilter>().sharedMesh=saved;
            var renderer=go.AddComponent<MeshRenderer>();renderer.sharedMaterial=mat;renderer.shadowCastingMode=ShadowCastingMode.Off;
        }
    }
}
