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
            var rails=Group("Pretiles y balaustres",parent);
            var wings=SubReaderWings();
            var ground=new SubRailGround(parent.Find("Terrazas y calles"));
            var stone=new SubGeometry();var iron=new SubGeometry();var pillars=new SubGeometry();
            Physics.SyncTransforms();
            foreach(var terrace in plan.terrazas)
            {
                var pts=terrace.puntos.Select(p=>p.World).ToArray();
                var seats=SubTerraceRailSeats(pts,.181f);
                for(int i=0;i<pts.Length;i++)
                {
                    int next=(i+1)%pts.Length;
                    SubEdge(rails,stone,iron,pillars,pts[i],pts[next],seats[i],seats[next],plan.pasos,null,terrace.nombre,wings,ground);
                }
            }
            foreach(var walk in plan.pasos)
            {
                if(walk.nombre=="Escalera interior del archivo")continue; // Los muros y la balaustrada de la sala ya contienen la escalera.
                var pts=walk.puntos.Select(p=>p.World).ToArray();
                var side=SubWalkSides(pts,walk.ancho);
                var seats=SubWalkSides(pts,walk.ancho-.362f);
                for(int i=0;i<pts.Length-1;i++)
                    foreach(float sign in new[]{-1f,1f})
                        SubEdge(rails,stone,iron,pillars,pts[i]+sign*side[i],pts[i+1]+sign*side[i+1],pts[i]+sign*seats[i],pts[i+1]+sign*seats[i+1],plan.pasos,walk,walk.nombre,wings,ground);
            }
            var sill=plan.terrazas.First(t=>t.nombre=="Umbral del Corazón Blanco");
            SubGateReturns(rails,stone,sill);
            pillars.Save("Pilares de los pretiles",rails,SubCap);
            stone.Save("Pretiles de cantería",rails,SubCap);iron.Save("Pasamanos y barrotes",rails,SubMat("Hierro del puente","514256"));
        }
        static void SubGateReturns(Transform parent,SubGeometry stone,SubTerrace terrace)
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
                int blocks=Mathf.Max(1,Mathf.CeilToInt(Mathf.Abs(cliff-jamb)/.48f));
                for(int i=0;i<blocks;i++)
                {
                    var a=center;var b=center;
                    a.x=Mathf.Lerp(jamb,cliff,(i+.01f)/blocks);b.x=Mathf.Lerp(jamb,cliff,(i+.99f)/blocks);
                    stone.Beam(a+Vector3.up*.27f,b+Vector3.up*.27f,.25f,.54f);
                    stone.Beam(a+Vector3.up*.57f,b+Vector3.up*.57f,.32f,.07f);
                }
                var wall=Group("Murete contra la jamba del portón",parent).gameObject;
                wall.transform.position=new Vector3((jamb+cliff)*.5f,center.y+.30f,center.z);
                wall.AddComponent<BoxCollider>().size=new Vector3(Mathf.Abs(cliff-jamb),.64f,.31f);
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
        static void SubEdge(Transform parent,SubGeometry stone,SubGeometry iron,SubGeometry pillars,Vector3 a,Vector3 b,Vector3 seatA,Vector3 seatB,SubWalk[] routes,SubWalk owner,string nombre,Vector3[][] readerWings,SubRailGround ground)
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
                bool limit=j<n && !insideLibrary && !crossing && (!SubHasFloor(left) || !SubHasFloor(right))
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
                var mid=(l+r)*.5f;
                var fence=Group("Pretil · "+nombre,parent).gameObject;
                Vector3 horizontal=r-l;horizontal.y=0;
                fence.transform.SetPositionAndRotation(mid,Quaternion.LookRotation((r-l).normalized,Vector3.up));
                var collider=fence.AddComponent<BoxCollider>();
                collider.center=Vector3.up*.37f;collider.size=new Vector3(.12f,.86f,length+.012f);
                SubRailPlinth(stone,ground,l,r);
                iron.Beam(l+Vector3.up*.47f,r+Vector3.up*.47f,.07f,.07f);
                iron.Beam(l+Vector3.up*.28f,r+Vector3.up*.28f,.035f,.035f);
                int columns=Mathf.Max(1,Mathf.RoundToInt(length/1.65f));
                for(int c=0;c<=columns;c++)
                {
                    var post=Vector3.Lerp(l,r,(float)c/columns);
                    if(ground.Foot(post,out var lowest) && ground.NewPillar(post))
                    {
                        var foot=post;foot.y=lowest-.018f;
                        pillars.Beam(foot,post+Vector3.up*.54f,.19f,.21f);
                        pillars.Beam(post+Vector3.up*.53f,post+Vector3.up*.59f,.24f,.25f);
                    }
                    if(c<columns)for(int inset=1;inset<=3;inset++)
                    {
                        var bal=Vector3.Lerp(l,r,(c+inset*.25f)/columns);
                        iron.Beam(bal+Vector3.up*.12f,bal+Vector3.up*.48f,.035f,.045f);
                    }
                }
            }
        }
    }
}
