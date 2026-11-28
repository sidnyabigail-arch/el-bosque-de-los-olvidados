using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static bool SubCrossedByWalk(Vector3 p,SubWalk[] routes,SubWalk owner)
        {
            foreach(var walk in routes)
            {
                if(walk==owner)continue;
                for(int i=1;i<walk.puntos.Length;i++)
                {
                    var a=walk.puntos[i-1].World;var b=walk.puntos[i].World;
                    var ab=new Vector2(b.x-a.x,b.z-a.z);
                    var ap=new Vector2(p.x-a.x,p.z-a.z);
                    float t=Vector2.Dot(ap,ab)/Mathf.Max(.00001f,ab.sqrMagnitude);
                    if((t<0 && i==1) || (t>1 && i==walk.puntos.Length-1))continue;
                    t=Mathf.Clamp01(t);
                    float y=Mathf.Lerp(a.y,b.y,t);
                    if(Mathf.Abs(p.y-y)>.92f)continue;
                    if((ap-t*ab).sqrMagnitude<Mathf.Pow(walk.ancho*.5f+.035f,2))return true;
                }
            }
            return false;
        }
        // Planta de las dos alas del Lector. Su suelo y las paredes traseras están
        // en el FBX: un borde de terraza que pase por este pasillo no es un cantil.
        static Vector3[][] SubReaderWings()
        {
            var a=SubPixel(1055,538,2.4f);var b=SubPixel(1316,465,2.4f);var c=SubPixel(1504,564,2.4f);
            var left=(b-a).normalized;var right=(c-b).normalized;
            var n=Vector3.Cross(left,Vector3.up);var m=Vector3.Cross(right,Vector3.up);
            var bisector=(n+m)/(1+Vector3.Dot(n,m));
            a-=left*.13f;c+=right*.13f;
            const float front=-.14f,back=1.44f;
            return new[]{
                new[]{a+n*front,b+bisector*front,b+bisector*back,a+n*back},
                new[]{b+bisector*front,c+m*front,c+m*back,b+bisector*back}
            };
        }
        static void SubParapets(Transform parent, SubPlan plan)
        {
            var streets=parent.Find("Terrazas y calles");
            var wings=SubReaderWings();
            var ground=new SubRailGround(streets);
            // El trazado base también conserva barandas físicas con el kit de cantería.
            if(subPieces.Count==0)
            {
                SubLoadModels();
                foreach(var key in subPieces.Keys.Where(key=>!SubRailNames.Contains(key)).ToArray())
                    subPieces.Remove(key);
            }
            subRailSlopes.Clear();
            Physics.SyncTransforms();
            foreach(var terrace in plan.terrazas)
            {
                var edgeGroup=Group("Pretiles y balaustres",streets.Find(terrace.nombre));
                var pts=terrace.puntos.Select(p=>p.World).ToArray();
                var seats=SubTerraceRailSeats(pts,.181f);
                for(int i=0;i<pts.Length;i++)
                {
                    int next=(i+1)%pts.Length;
                    SubEdge(edgeGroup,pts[i],pts[next],seats[i],seats[next],plan.pasos,null,terrace.nombre,wings,ground);
                }
            }
            foreach(var walk in plan.pasos)
            {
                if(walk.nombre=="Escalera interior del archivo")continue; // Los muros y la balaustrada de la sala ya contienen la escalera.
                var edgeGroup=Group("Pretiles y balaustres",streets.Find(walk.nombre));
                var pts=walk.puntos.Select(p=>p.World).ToArray();
                var side=SubWalkSides(pts,walk.ancho);
                var seats=SubWalkSides(pts,walk.ancho-.362f);
                for(int i=0;i<pts.Length-1;i++)
                    foreach(float sign in new[]{-1f,1f})
                        SubEdge(edgeGroup,pts[i]+sign*side[i],pts[i+1]+sign*side[i+1],pts[i]+sign*seats[i],pts[i+1]+sign*seats[i+1],plan.pasos,walk,walk.nombre,wings,ground);
            }
            var sill=plan.terrazas.First(t=>t.nombre=="Umbral del Corazón Blanco");
            SubGateReturns(Group("Muretes del portón",streets.Find(sill.nombre)),sill);
        }
        static void SubGateReturns(Transform parent,SubTerrace terrace)
        {
            // La reja ya bloquea sus hojas. Estos paramentos enlazan las dos jambas con
            // el cantil que muestra la pintura y dejan libre la abertura si las hojas se abren.
            Vector3 center=SubPixel(1379,154,3.6f);
            var boundary=terrace.puntos.Select(p=>p.World).ToArray();
            var ends=new List<float>();
            for(int i=0;i<boundary.Length;i++)
            {
                var a=boundary[i];var b=boundary[(i+1)%boundary.Length];
                if((a.z>center.z)==(b.z>center.z))continue;
                ends.Add(Mathf.Lerp(a.x,b.x,(center.z-a.z)/(b.z-a.z)));
            }
            foreach(var end in ends)
            {
                float direction=Mathf.Sign(end-center.x);
                float jamb=center.x+direction*1.24f;
                float cliff=end+direction*.40f;
                var a=new Vector3(jamb,center.y,center.z);
                var b=new Vector3(cliff,center.y,center.z);
                int count=Mathf.Max(1,Mathf.RoundToInt(Vector3.Distance(a,b)));
                for(int i=0;i<count;i++)
                {
                    var start=Vector3.Lerp(a,b,(float)i/count);
                    var to=Vector3.Lerp(a,b,(float)(i+1)/count);
                    SubRailModule(parent,"Murete_De_Jamba",start,to,1,1);
                }
            }
        }
        static bool SubFloorBesideRamp(Vector3 p)
        {
            return Physics.RaycastAll(p+Vector3.up*1.04f,Vector3.down,2.08f,~0,QueryTriggerInteraction.Ignore)
                .Any(hit=>hit.collider is MeshCollider && hit.normal.y>.62f);
        }
        static bool SubHasFloor(Vector3 p)
        {
            return Physics.RaycastAll(p+Vector3.up*.45f,Vector3.down,.9f,~0,QueryTriggerInteraction.Ignore)
                .Any(hit=>hit.collider is MeshCollider && hit.normal.y>.58f && Mathf.Abs(hit.point.y-p.y)<.42f);
        }
        static void SubEdge(Transform parent,Vector3 a,Vector3 b,Vector3 seatA,Vector3 seatB,SubWalk[] routes,SubWalk owner,string nombre,Vector3[][] readerWings,SubRailGround ground)
        {
            var dir=b-a;dir.y=0;
            var perp=Vector3.Cross(dir.normalized,Vector3.up);
            int n=Mathf.Max(1,Mathf.CeilToInt(dir.magnitude/.10f));
            int first=-1;
            for(int j=0;j<=n;j++)
            {
                Vector3 p=Vector3.Lerp(a,b,(j+.5f)/n);
                // Conservar el paso donde otra terraza o rampa llega a la misma altura.
                Vector3 left=p+perp*.28f,right=p-perp*.28f;
                bool crossing=SubCrossedByWalk(p,routes,owner) && (SubFloorBesideRamp(left) && SubFloorBesideRamp(right));
                bool insideLibrary=Mathf.Abs(p.y-2.4f)<.18f && readerWings.Any(wing=>SubInsideOpening(p,wing));
                var seat=Vector3.Lerp(seatA,seatB,(j+.5f)/n);
                // El rellano incluye la cápsula que gira al final de la ruta. El extremo de un
                // pilar tiene más anchura que el antiguo cajón que simulaba toda la baranda.
                bool landing=routes.Any(route=>route!=owner &&
                    (SubRailLanding(seat,route.puntos[0].World) || SubRailLanding(seat,route.puntos[route.puntos.Length-1].World)));
                bool limit=j<n && !landing && !insideLibrary && !crossing && (!SubHasFloor(left) || !SubHasFloor(right))
                    && ground.Foot(seat,out _);
                if(limit && first<0)first=j;
                if(limit || first<0)continue;
                Vector3 l=Vector3.Lerp(seatA,seatB,(float)first/n),r=Vector3.Lerp(seatA,seatB,(float)j/n);first=-1;
                // Un pilar terminal tiene cuerpo también a lo largo del tramo.
                // Si cruza el último peldaño, replegarlo hasta sentar toda su planta.
                var shift=(r-l).normalized*.016f;
                for(int k=0;k<13 && !ground.Foot(l,out _);k++)l+=shift;
                for(int k=0;k<13 && !ground.Foot(r,out _);k++)r-=shift;
                if(Vector3.Dot(r-l,shift)<=0 || !ground.Foot(l,out _) || !ground.Foot(r,out _))continue;
                float length=Vector3.Distance(l,r);
                if(length<.14f)continue;
                SubRailSpan(parent,ground,l,r);
            }
        }

        static bool SubRailLanding(Vector3 seat,Vector3 end)
        {
            if(Mathf.Abs(seat.y-end.y)>.32f)return false;
            float x=seat.x-end.x,z=seat.z-end.z;
            return x*x+z*z<.40f*.40f;
        }

        static readonly string[] SubRailNames={"Pretil_De_Canteria","Pilar_De_Pretil","Remate_De_Pretil","Pasamanos_Con_Barrotes","Murete_De_Jamba"};
        static readonly Dictionary<(string,int),Mesh> subRailSlopes=new Dictionary<(string,int),Mesh>();

        static void SubRailSpan(Transform parent,SubRailGround ground,Vector3 a,Vector3 b)
        {
            var axis=b-a;axis.y=0;
            var side=Vector3.Cross(axis.normalized,Vector3.up)*.073f;
            int count=Mathf.Max(1,Mathf.CeilToInt(axis.magnitude/1.65f));
            for(int i=0;i<count;i++)
            {
                var p=Vector3.Lerp(a,b,(float)i/count);
                var q=Vector3.Lerp(a,b,(float)(i+1)/count);
                float gap=Vector2.Distance(new Vector2(p.x,p.z),new Vector2(q.x,q.z));
                if(gap<.36f)
                {
                    SubRailPost(parent,ground,(p+q)*.5f,axis);
                    continue;
                }

                // Desde la cara inferior del sillar hasta la huella más baja a lo largo del tramo.
                int samples=Mathf.Max(2,Mathf.CeilToInt(gap/.06f));
                float buried=.014f;
                for(int sample=0;sample<=samples;sample++)
                {
                    var foot=Vector3.Lerp(p,q,(float)sample/samples);
                    buried=Mathf.Max(buried,foot.y-ground.SillBed(foot,side)+.014f);
                }
                SubRailModule(parent,"Pretil_De_Canteria",p-Vector3.up*buried,q-Vector3.up*buried,
                              1.60f,(.14f+buried)/.14f);
                SubRailModule(parent,"Pasamanos_Con_Barrotes",p+Vector3.up*.12f,q+Vector3.up*.12f,1.60f,1);
                if(i==0)SubRailPost(parent,ground,p,axis);
                SubRailPost(parent,ground,q,axis);
            }
        }

        static void SubRailPost(Transform parent,SubRailGround ground,Vector3 p,Vector3 axis)
        {
            if(!ground.Foot(p,out var bed) || !ground.NewPillar(p))return;
            var basePoint=new Vector3(p.x,bed-.012f,p.z);
            float top=p.y+.53f;
            var yaw=Quaternion.LookRotation(Vector3.Cross(axis.normalized,Vector3.up),Vector3.up);
            var post=SubRailObject(parent,"Pilar_De_Pretil",basePoint,yaw,Vector3.one,0);
            post.transform.localScale=new Vector3(1,(top-basePoint.y)/.53f,1);
            SubRailObject(parent,"Remate_De_Pretil",new Vector3(p.x,top,p.z),yaw,Vector3.one,0);
        }

        static void SubRailModule(Transform parent,string piece,Vector3 a,Vector3 b,float nominal,float heightScale)
        {
            var axis=b-a;axis.y=0;
            var yaw=Quaternion.LookRotation(Vector3.Cross(axis.normalized,Vector3.up),Vector3.up);
            var scale=new Vector3(axis.magnitude/nominal,heightScale,1);
            // El desnivel se aplica en Y según X. Así cada balaustre y cada junta permanecen a plomo.
            int risePerMetre=Mathf.RoundToInt(1000*(b.y-a.y)/(nominal*heightScale));
            SubRailObject(parent,piece,(a+b)*.5f,yaw,scale,risePerMetre);
        }

        static GameObject SubRailObject(Transform parent,string piece,Vector3 position,Quaternion yaw,Vector3 scale,int rise)
        {
            var source=subPieces[piece];
            Mesh mesh=source.mesh;
            if(rise!=0 && !subRailSlopes.TryGetValue((piece,rise),out mesh))
            {
                mesh=UnityEngine.Object.Instantiate(source.mesh);
                var vertices=mesh.vertices;
                for(int i=0;i<vertices.Length;i++)vertices[i].y+=vertices[i].x*rise*.001f;
                mesh.vertices=vertices;mesh.RecalculateNormals();mesh.RecalculateBounds();
                mesh=SubSaveEditableMesh(mesh,piece+" · pendiente "+rise);
                subRailSlopes.Add((piece,rise),mesh);
            }
            var go=SubMeshObject(piece,parent,position,mesh,source.mats);
            go.transform.rotation=yaw;
            go.transform.localScale=scale;
            if(piece=="Pasamanos_Con_Barrotes" || piece=="Pretil_De_Canteria")
                go.AddComponent<MeshCollider>().sharedMesh=mesh;
            else
            {
                var collider=go.AddComponent<BoxCollider>();
                collider.center=mesh.bounds.center;
                collider.size=mesh.bounds.size;
            }
            return go;
        }
    }
}
