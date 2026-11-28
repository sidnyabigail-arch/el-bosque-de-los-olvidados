using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Un perfil de agua alimenta tanto la superficie como el lecho de roca que la sostiene.
        // La altura se conserva en el espacio del nivel incluso bajo una calle o un puente.
        readonly struct SubRiverPoint
        {
            public readonly Vector3 center;
            public readonly float radius;
            public readonly bool falls;
            public SubRiverPoint(Vector3 p,float halfWidth,bool isFalls=false){center=p;radius=halfWidth;falls=isFalls;}
        }
        static SubRiverPoint SubCrossSection(int x,int y,float height,float width)=>
            new SubRiverPoint(SubPixel(x,y,height),width);
        static SubRiverPoint SubRiverWorld(float x,float y,float z,float width)=>
            new SubRiverPoint(new Vector3(x,y,z),width);
        // La bóveda reconstruida tiene 1,95 m de luz. El canal cruza por el
        // centro del arco; su soporte y la lámina comparten el mismo giro.
        static Pose SubEasternFallsPose()=>new Pose(
            SubPixel(1320,839,-2.1f)+new Vector3(-.66f,0,.25f),Quaternion.Euler(0,28f,0));
        static SubRiverPoint[] SubFallsProfile(Pose pose,float size)
        {
            var outlet=SubPixel(1320,839,-2.1f);
            var list=new List<SubRiverPoint>();
            foreach(var p in new (int x,int y,float h,int w)[]{
                (1292,657,.66f,21),(1291,666,.65f,22),(1289,687,.20f,23),(1288,705,-.20f,31),
                (1290,717,-.22f,46),(1298,733,-.24f,43),(1312,755,-.27f,45),(1329,767,-.29f,34),
                (1329,784,-.60f,33),(1329,804,-1.03f,33),(1329,810,-1.07f,40),(1334,823,-1.10f,42),
                (1338,830,-1.11f,32),(1338,841,-1.37f,32),(1337,854,-1.72f,31),(1335,868,-2.09f,39),(1332,875,-2.11f,41)})
            {
                int j=list.Count;
                float ripple=Mathf.Sin(6*.91f+j*.18f)*.010f;
                var point=SubPixel(p.x,p.y+Mathf.Sin(6*.65f+j*.3f)*1.1f,p.h+ripple);
                float width=(SubPixel(p.x+p.w*.5f,p.y,p.h)-SubPixel(p.x,p.y,p.h)).x;
                list.Add(new SubRiverPoint(size*(point-outlet),size*width,true));
            }
            // El salto se modela desde su desagüe. La profundidad medida en la
            // pintura, por sí sola, sitúa el último pie detrás de su labio.
            for(int j=list.Count-2;j>=0;j--)
            {
                var current=list[j];var next=list[j+1];var center=current.center;
                float advance=size*(center.y-next.center.y>.12f*size?.115f:.045f);
                center.z=Mathf.Max(center.z,next.center.z+advance);
                list[j]=new SubRiverPoint(center,current.radius,true);
            }
            for(int j=0;j<list.Count;j++)
            {
                var section=list[j];
                list[j]=new SubRiverPoint(pose.position+pose.rotation*section.center,section.radius,true);
            }
            return list.ToArray();
        }
        static List<SubRiverPoint[]> SubStreams(bool bedsOfFalls)
        {
            var north=SubFallsProfile(new Pose(SubPixel(802,310,-.02f),Quaternion.identity),.53f);
            var east=SubFallsProfile(SubEasternFallsPose(),1);
            var head=north[north.Length-1];var outlet=east[east.Length-1];
            var upper=new[]{head,SubCrossSection(790,331,-.04f,.44f),SubCrossSection(768,343,-.06f,.50f),
                SubRiverWorld(-4.55f,-.35f,10.6f,.47f),SubRiverWorld(-5.83f,-.74f,10,.49f),
                SubRiverWorld(-7.52f,-1.37f,9.19f,.34f),SubCrossSection(620,438,-1.38f,.35f),
                SubCrossSection(633,448,-1.40f,.39f),SubCrossSection(650,458,-1.41f,.43f),
                SubCrossSection(666,467,-1.42f,.48f),SubCrossSection(690,480,-1.43f,.50f),
                SubRiverWorld(-4.2f,-1.60f,5.7f,.54f),SubRiverWorld(-3.4f,-2.4f,5.35f,.50f),
                SubRiverWorld(-2.15f,-3.42f,5.28f,.55f),SubRiverWorld(-.86f,-3.83f,5.70f,.63f)};
            var lower=new[]{SubRiverWorld(2.30f,-2.18f,-12.40f,.42f),SubCrossSection(1074,887,-2.22f,.43f),
                SubCrossSection(1067,900,-2.23f,.48f),SubCrossSection(1079,915,-2.24f,.54f),
                SubCrossSection(1125,931,-2.25f,.63f),SubCrossSection(1189,949,-2.26f,.70f),
                SubCrossSection(1238,972,-2.28f,.72f),SubCrossSection(1302,999,-2.31f,.70f),
                SubCrossSection(1345,1026,-2.33f,.62f),SubRiverWorld(7.75f,-2.60f,-20,.64f),
                SubRiverWorld(6.92f,-3.24f,-20.5f,.67f),SubRiverWorld(4.8f,-3.83f,-19.15f,.73f)};
            var join=new[]{outlet,SubRiverWorld(6.19f,-2.15f,-13.76f,.48f),
                SubRiverWorld(6.29f,-2.20f,-15.1f,.49f),SubRiverWorld(6.1f,-2.30f,-16.6f,.54f)};
            var result=new List<SubRiverPoint[]>{upper,lower,join};
            if(bedsOfFalls){result.Add(north);result.Add(east);}
            return result;
        }
        const float SubCurrentAcceleration=1.5f;

        static void SubStreamShelves(Transform root)
        {
            var water=new SubGeometry();
            var sections=new Dictionary<Vector3,(float bank,float distance,float flow,float width,float slope)>();
            foreach(var reach in SubStreams(false))
            {
                Vector3 lastLeft=default,lastRight=default;
                float distance=0,flow=0,previousSpeed=1;
                for(int i=0;i<reach.Length;i++)
                {
                    var tangent=(reach[Mathf.Min(i+1,reach.Length-1)].center-reach[Mathf.Max(i-1,0)].center).normalized;
                    float slope=Mathf.Clamp01(-tangent.y);
                    float speed=Mathf.Lerp(1,SubCurrentAcceleration,slope);
                    var across=Vector3.Cross(Vector3.up,tangent).normalized*reach[i].radius;
                    var left=reach[i].center-across;var right=reach[i].center+across;
                    if(i>0)
                    {
                        float length=Vector3.Distance(reach[i-1].center,reach[i].center);
                        distance+=length;
                        flow+=length*.5f*(1f/previousSpeed+1f/speed);
                        water.TopQuad(lastLeft,lastRight,right,left);
                    }
                    float width=2*reach[i].radius;
                    sections[left]=(0,distance,flow,width,slope);
                    sections[right]=(1,distance,flow,width,slope);
                    lastLeft=left;lastRight=right;previousSpeed=speed;
                }
            }
            var channel=water.Save("Remansos bajo las arcadas",root,SubWater(SubSurface.Cauce));
            var mesh=channel.GetComponent<MeshFilter>().sharedMesh;
            // Mismo contrato que el río de Valdara en SandboxBuilder.BuildWater.
            var banks=new List<Vector3>(mesh.vertexCount);
            var downstream=new List<Vector2>(mesh.vertexCount);
            var channelSize=new List<Vector3>(mesh.vertexCount);
            // Las claves son los puntos de construcción, anteriores al centrado del pivote de agua.
            foreach(var vertex in water.WorldVertices)
            {
                var s=sections[vertex];
                banks.Add(new Vector3(s.bank,s.distance,1));
                downstream.Add(new Vector2(s.flow,0));
                channelSize.Add(new Vector3(s.width,s.width,s.slope));
            }
            mesh.SetUVs(0,banks);
            mesh.SetUVs(1,downstream);
            mesh.SetUVs(2,channelSize);
            UnityEditor.EditorUtility.SetDirty(mesh);
        }
        static float SubStreamBed(Vector2 p,float original,List<SubRiverPoint[]> reaches,float noise)
        {
            float best=float.PositiveInfinity,bed=original,blend=0,waterfallCut=float.PositiveInfinity;
            foreach(var reach in reaches)for(int i=1;i<reach.Length;i++)
            {
                var a=reach[i-1];var b=reach[i];
                Vector2 pa=new Vector2(a.center.x,a.center.z),pb=new Vector2(b.center.x,b.center.z);
                Vector2 span=pb-pa;
                float t=Mathf.Clamp01(Vector2.Dot(p-pa,span)/Mathf.Max(.0001f,span.sqrMagnitude));
                float width=Mathf.Lerp(a.radius,b.radius,t);
                float dist=Vector2.Distance(p,pa+span*t);
                float edge=dist-width;
                float water=Mathf.Lerp(a.center.y,b.center.y,t);
                // Una celda de esquisto mide 32 cm. En una caída puede alcanzar
                // dos pozas a cotas diferentes. Se talla por la más baja para que
                // el triángulo que las une no atraviese el frente de agua.
                if(a.falls && b.falls && edge<.60f)
                {
                    float margin=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.10f,.60f,edge));
                    float low=Mathf.Lerp(water-.34f,Mathf.Max(original,water+.32f),margin);
                    waterfallCut=Mathf.Min(waterfallCut,low);
                }
                if(edge>=best || edge>1.3f)continue;
                best=edge;
                float bank=Mathf.SmoothStep(0,1,Mathf.InverseLerp(-.28f,.11f,edge));
                bed=water-.20f+bank*(.47f+.15f*noise);
                blend=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.20f,1.3f,edge));
            }
            return Mathf.Min(Mathf.Lerp(original,bed,blend),waterfallCut);
        }
    }
}
