using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Índice transitorio de las caras horizontales que verá el jugador. El firme
        // inclinado e invisible del CharacterController no es asiento de cantería.
        sealed class SubRailGround
        {
            struct Face { public Vector3 a,b,c; public float y; }
            readonly Dictionary<Vector2Int,List<Face>> cells=new Dictionary<Vector2Int,List<Face>>();
            readonly List<Vector3> posts=new List<Vector3>();
            static Vector2Int Cell(Vector3 p)=>new Vector2Int(Mathf.FloorToInt(p.x),Mathf.FloorToInt(p.z));
            public SubRailGround(Transform streets)
            {
                foreach(var f in streets.GetComponentsInChildren<MeshFilter>())
                {
                    var name=f.name;
                    if(!name.EndsWith(" - suelo") && !name.EndsWith(" - losas") && !name.Contains(" - huellas de caliza ") && !name.EndsWith(" - alzados"))continue;
                    var mesh=f.sharedMesh;var verts=mesh.vertices;var indices=mesh.triangles;
                    for(int i=0;i<indices.Length;i+=3)
                    {
                        var a=f.transform.TransformPoint(verts[indices[i]]);var b=f.transform.TransformPoint(verts[indices[i+1]]);var c=f.transform.TransformPoint(verts[indices[i+2]]);
                        if(Mathf.Abs(a.y-b.y)>.0005f || Mathf.Abs(b.y-c.y)>.0005f || Vector3.Cross(b-a,c-a).y<.000001f)continue;
                        var lo=Cell(Vector3.Min(a,Vector3.Min(b,c)));var hi=Cell(Vector3.Max(a,Vector3.Max(b,c)));
                        var face=new Face{a=a,b=b,c=c,y=a.y};
                        for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++)
                        {
                            var key=new Vector2Int(x,z);if(!cells.TryGetValue(key,out var list))cells.Add(key,list=new List<Face>());
                            list.Add(face);
                        }
                    }
                }
            }
            bool Height(Vector3 p,out float floor)
            {
                floor=float.NegativeInfinity;
                if(!cells.TryGetValue(Cell(p),out var list))return false;
                foreach(var t in list)
                {
                    if(Mathf.Abs(t.y-p.y)>.175f || t.y<=floor)continue;
                    if(SubArea(t.a,t.b,p)>.000003f || SubArea(t.b,t.c,p)>.000003f || SubArea(t.c,t.a,p)>.000003f)continue;
                    floor=t.y;
                }
                return !float.IsNegativeInfinity(floor);
            }
            public bool Foot(Vector3 p,out float low)
            {
                low=float.PositiveInfinity;float high=float.NegativeInfinity;
                for(int x=-2;x<=2;x++)for(int z=-2;z<=2;z++)
                {
                    var corner=p+new Vector3(x*.0485f,0,z*.0535f);
                    if(!Height(corner,out float h))return false;
                    low=Mathf.Min(low,h);high=Mathf.Max(high,h);
                }
                return high-low<.15f;
            }
            public float SillBed(Vector3 p,Vector3 halfWidth)
            {
                float lowest=float.PositiveInfinity;
                for(int i=-2;i<=2;i++)
                    if(Height(p+halfWidth*(i*.5f),out var y))lowest=Mathf.Min(lowest,y);
                // Si la junta coincide con la contrahuella, el bloque sigue entero
                // entre sus caras de apoyo. Nunca se interrumpe bajo una varilla.
                return float.IsPositiveInfinity(lowest)?p.y-.14f:lowest;
            }
            public bool NewPillar(Vector3 foot)
            {
                foreach(var old in posts)if((old-foot).sqrMagnitude<.055f*.055f)return false;
                posts.Add(foot);return true;
            }
        }
        // Inglete sobre la poligonal cerrada. Los dos tramos que llegan a una
        // esquina comparten el mismo asiento, incluso en un rincón entrante.
        static Vector3[] SubTerraceRailSeats(Vector3[] vertices,float inset)
        {
            var result=new Vector3[vertices.Length];float winding=0;
            for(int i=0;i<vertices.Length;i++)winding+=SubArea(Vector3.zero,vertices[i],vertices[(i+1)%vertices.Length]);
            float orientation=Mathf.Sign(winding);
            for(int i=0;i<vertices.Length;i++)
            {
                var p=vertices[i];
                var before=Vector3.Cross((p-vertices[(i+vertices.Length-1)%vertices.Length]).normalized,Vector3.up)*orientation;
                var after=Vector3.Cross((vertices[(i+1)%vertices.Length]-p).normalized,Vector3.up)*orientation;
                var joint=(before+after).normalized;
                result[i]=p+joint*(inset/Mathf.Max(.38f,Vector3.Dot(joint,after)));
            }
            return result;
        }
    }
}
