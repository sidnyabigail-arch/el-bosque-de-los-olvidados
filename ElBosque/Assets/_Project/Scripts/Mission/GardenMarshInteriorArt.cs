using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Vidrieras botánicas y registrador de presión montados en la envolvente interior.</summary>
    public sealed class GardenMarshInteriorArt : MonoBehaviour
    {
        Mesh ornament;

        internal static void Install(Transform room, bool garden)
        {
            if (!room || room.Find("Ornamentos de pared")) return;
            var detail = new GameObject("Ornamentos de pared").AddComponent<GardenMarshInteriorArt>();
            detail.transform.SetParent(room, false);
            detail.Build(room, garden);
        }

        void OnDestroy()
        {
            if (ornament) Destroy(ornament);
        }

        void Build(Transform room, bool garden)
        {
            var renderers = room.GetComponentsInChildren<MeshRenderer>(true);
            var palette = new List<Material>();
            Material Finish(string part)
            {
                foreach (var r in renderers)
                    if (r.name == part && r.sharedMaterial) return r.sharedMaterial;
                return null;
            }
            Material Pigment(string name, Material fallback)
            {
                foreach (var r in renderers)
                    foreach (var mat in r.sharedMaterials)
                        if (mat && mat.name == name) return mat;
                return fallback;
            }
            if (garden)
                palette.AddRange(new[] {Finish("Marco"), Finish("Hoja"), Finish("Azogue"), Finish("BancoDeTopes"), Pigment("Hoja verde", Finish("Planta_Maceta")), Finish("Maceta")});
            else
                palette.AddRange(new[] {Pigment("Metal gris", Finish("Durmiente")), Pigment("Metal oxidado", Finish("Cadran_De_Presion")), Pigment("Oro del pantano", Finish("Candil_De_Orilla")), Finish("Tabla_Ponton_B"), Pigment("PiedraCalida", Finish("Tabla_Ponton_B")), Pigment("Cuerda", Finish("Durmiente"))});
            if (palette.Contains(null))
            {
                Debug.LogWarning("Faltan pigmentos para el interior de " + room.name, room);
                Destroy(gameObject);
                return;
            }

            var model = new OrnamentMesh();
            if (garden) Conservatory(model);
            else Recorder(model);
            ornament = model.Create(garden ? "Nervaduras de las estaciones" : "Registrador del Coro");
            gameObject.AddComponent<MeshFilter>().sharedMesh = ornament;
            gameObject.AddComponent<MeshRenderer>().sharedMaterials = palette.ToArray();
        }

        static void Conservatory(OrnamentMesh m)
        {
            // Tres cerchas sobre el paso, con enjutas caladas y hojas de latón.
            foreach (float z in new[]{-1.72f, 1.14f, 3.86f})
            {
                for (int side=-1; side<=1; side+=2)
                {
                    Vector3 Post(float x, float y) => new Vector3(side*x,y,z);
                    m.Rod(3, Post(3.57f,.20f), Post(3.57f,2.92f),.065f);
                    m.Arc(0, Post(3.57f,2.14f), Post(3.49f,3.25f), Post(1.84f,3.46f), .044f);
                    m.Rod(0, Post(3.57f,2.94f), Post(1.84f,3.46f), .035f);
                    m.Arc(1, Post(3.52f,2.46f), Post(3.13f,2.81f), Post(3.08f,3.05f), .018f);
                    m.Leaf(1, Post(3.29f,2.70f), Post(3.03f,2.94f), .060f);
                }
            }
            // Dos cestas de esquejes y dos parras jóvenes trepan por la carpintería lateral.
            foreach (int side in new[]{-1,1})
            {
                m.Frame(new Vector3(side*2.87f,1.88f,side<0?-.63f:1.63f),side<0?40:-30);
                m.Vessel(5,.25f,.34f,.25f);
                for (int cord=0;cord<3;cord++)
                {
                    float a=cord*2*Mathf.PI/3;
                    m.Rod(3,new Vector3(.31f*Mathf.Cos(a),.22f,.31f*Mathf.Sin(a)),new Vector3(0,.95f,0),.014f);
                }
                for(int stem=0;stem<7;stem++)
                {
                    float a=stem*2*Mathf.PI/7;
                    var dir=new Vector3(Mathf.Cos(a),0,Mathf.Sin(a));
                    var top=new Vector3(0,.15f,0);
                    var shoulder=dir*(.24f+.03f*(stem%3))+Vector3.up*.41f;
                    var end=dir*(.42f+.05f*(stem%2))-Vector3.up*(.14f+.10f*(stem%3));
                    m.Arc(4,top,shoulder+Vector3.up*.18f,shoulder,.015f);
                    for(int n=0;n<5;n++)
                    {
                        float t=n*.20f;
                        var point=Vector3.Lerp(shoulder,end,t);
                        var next=Vector3.Lerp(shoulder,end,t+.20f);
                        m.Rod(4,point,next,.013f);
                        var lateral=Vector3.Cross(dir,Vector3.up)*((n%2==0?1:-1)*.105f);
                        m.Leaf(4,point,point+lateral+dir*.095f-Vector3.up*.10f,.060f);
                    }
                }
                m.Frame(new Vector3(side*3.43f,0,-.72f),side<0?90:-90);
                for (int shoot=0;shoot<2;shoot++)
                {
                    Vector3 Cane(float t) => new Vector3(shoot*.26f+.12f*Mathf.Sin(5*t+shoot),.38f+1.72f*t,.03f);
                    for (int node=0;node<8;node++)
                    {
                        float t=node/8f;
                        var joint=Cane(t);
                        m.Rod(4,joint,Cane(t+.125f),.022f);
                        var tip=joint+new Vector3((node%2==0?1:-1)*.29f,.25f,-.05f);
                        m.Leaf(4,joint,tip,.105f);
                    }
                }
            }
            m.Frame(Vector3.zero,0);
            // La rosácea queda detrás de la reja y por encima de la inscripción jugable.
            var center = new Vector3(0,2.30f,4.27f);
            m.Ring(0, center,.91f,.042f);
            m.Ring(1, center,.80f,.022f);
            m.Ring(1, center,.20f,.035f);
            for (int i=0;i<12;i++)
            {
                float a = Mathf.PI*i/6f;
                var radial = new Vector3(Mathf.Sin(a),Mathf.Cos(a),0);
                m.Leaf(i%2==0?2:1, center+radial*.22f,center+radial*.74f,i%2==0?.104f:.055f);
                m.Rod(0,center+radial*.76f,center+radial*.89f,.023f);
            }
            foreach (int side in new[]{-1,1})
            {
                var a = center + new Vector3(side*.85f,-.20f,0);
                var b = center + new Vector3(side*2.94f,-.02f,0);
                m.Arc(0,a,center+new Vector3(side*1.72f,-.70f,0),b,.037f);
                for (int i=0;i<5;i++)
                {
                    var foot = center + new Vector3(side*(1.11f+i*.34f),-.33f,0);
                    m.Leaf(i%2==0?1:2,foot,foot+new Vector3(side*.24f,.22f+i*.032f,0),.072f);
                }
            }
        }

        static void Recorder(OrnamentMesh m)
        {
            // Un tambor de papel continuo enlaza la instrumentación de los dos bancos.
            const float z = 2.57f;
            var center = new Vector3(-.10f,1.71f,z);
            m.Box(3,center,new Vector3(2.14f,1.17f,.095f));
            m.Panel(4,center-Vector3.forward*.073f,new Vector2(1.81f,1.02f));
            foreach (int end in new[]{-1,1})
            {
                var x = center.x+end*.98f;
                m.Rod(1,new Vector3(x,1.13f,z-.09f),new Vector3(x,2.27f,z-.09f),.094f);
                foreach (float h in new[]{1.19f,2.20f})
                    m.Rod(2,new Vector3(x,h-.035f,z-.09f),new Vector3(x,h+.035f,z-.09f),.122f);
            }
            for (int channel=0;channel<3;channel++)
            {
                float y=1.40f+channel*.29f;
                var previous=new Vector3(-.99f,y,z-.085f);
                for (int i=1;i<=42;i++)
                {
                    float t=i/42f;
                    float d = (t-.28f-channel*.14f)*7f;
                    float peak = Mathf.Exp(-d*d)*Mathf.Sin(t*52f+channel);
                    var point=new Vector3(-.99f+t*1.78f,y+.126f*peak,z-.085f);
                    m.Rod(1,previous,point,.016f);
                    previous=point;
                }
            }
            // Conductos de cobre a ambos lados del pliego, detrás de las ventanas y los instrumentos.
            for(int i=0;i<3;i++)
            {
                float x=-1.14f-i*.12f;
                m.Rod(1,new Vector3(x,.74f,z-.04f),new Vector3(x,1.26f-i*.11f,z-.04f),.032f);
                m.Rod(1,new Vector3(x,1.26f-i*.11f,z-.04f),new Vector3(-.83f,1.26f-i*.11f,z-.04f),.032f);
            }
        
            // Carrete de reserva, cable de señal y ficha de lecturas en la pared oeste.
            m.Frame(new Vector3(-2.62f,0,.05f),-90f);
            foreach(float y in new[]{.86f,1.52f})
            {
                m.Box(3,new Vector3(0,y,-.17f),new Vector3(2.15f,.09f,.35f));
                foreach (float x in new[]{-.84f,.84f})
                    m.Rod(0,new Vector3(x,y-.28f,0),new Vector3(x,y-.06f,-.30f),.036f);
            }
            for(int i=0;i<5;i++)
            {
                float x=(i-2)*.39f, y=i%2==0?.91f:1.57f;
                m.Spool(new Vector3(x,y+.158f,-.19f),.15f,.20f);
            }
            m.Box(3,new Vector3(.62f,1.12f,-.17f),new Vector3(.52f,.36f,.30f));
            m.Panel(4,new Vector3(.62f,1.13f,-.325f),new Vector2(.23f,.105f));
            // Dos cables sostenidos con abrazaderas, terminados en sendas tomas.
            for(int row=0;row<2;row++)
            {
                float h=1.94f+row*.09f;
                for(int j=0;j<3;j++)
                {
                    float x=-1.65f+j*1.02f;
                    m.Arc(5,new Vector3(x,h,-.08f),new Vector3(x+.50f,h-.13f,-.12f),new Vector3(x+1.02f,h,-.08f),.023f);
                    m.Box(0,new Vector3(x,h,-.08f),new Vector3(.08f,.13f,.10f));
                }
            }
            m.Frame(new Vector3(2.62f,0,1.40f),90f);
            m.Box(3,new Vector3(0,1.58f,-.03f),new Vector3(1.00f,.93f,.08f));
            m.Panel(4,new Vector3(-.06f,1.57f,-.08f),new Vector2(.69f,.69f));
            m.Box(1,new Vector3(-.06f,1.89f,-.10f),new Vector3(.26f,.085f,.035f));
            for(int i=0;i<4;i++)
            {
                float h=1.74f-.105f*i;
                m.Rod(0,new Vector3(-.31f,h,-.093f), new Vector3(.07f+.05f*(i%2),h,-.093f),.012f);
            }
            // La llave cuelga de un tetón junto al parte, fuera de la puerta y el picaporte.
            var peg=new Vector3(.65f,1.95f,-.11f);
            m.Ring(1,peg,.078f,.027f);
            m.Rod(1,peg+Vector3.down*.065f,peg+Vector3.down*.42f,.038f);
            m.Rod(1,peg+new Vector3(0,-.40f,0),peg+new Vector3(.09f,-.49f,0),.035f);
            m.Rod(1,peg+new Vector3(0,-.40f,0),peg+new Vector3(-.09f,-.48f,0),.035f);
            m.Frame(Vector3.zero,0);
        }

        sealed class OrnamentMesh
        {
            readonly List<Vector3> vertices = new List<Vector3>();
            readonly List<int>[] indices = {new List<int>(),new List<int>(),new List<int>(),new List<int>(),new List<int>(),new List<int>()};

            Vector3 offset;
            Quaternion rotation=Quaternion.identity;

            public void Frame(Vector3 origin,float yaw)
            {
                offset=origin;
                rotation=Quaternion.Euler(0,yaw,0);
            }

            public void Box(int slot,Vector3 c,Vector3 size)
            {
                var x=Vector3.right*size.x*.5f;
                var y=Vector3.up*size.y*.5f;
                var z=Vector3.forward*size.z*.5f;
                Quad(slot,c-x-y-z,c-x+y-z,c+x+y-z,c+x-y-z);
                Quad(slot,c+x-y+z,c+x+y+z,c-x+y+z,c-x-y+z);
                Quad(slot,c-x+y-z,c-x+y+z,c+x+y+z,c+x+y-z);
                Quad(slot,c-x-y+z,c-x-y-z,c+x-y-z,c+x-y+z);
                Quad(slot,c-x-y+z,c-x+y+z,c-x+y-z,c-x-y-z);
                Quad(slot,c+x-y-z,c+x+y-z,c+x+y+z,c+x-y+z);
            }

            public void Vessel(int slot,float low,float high,float height)
            {
                for (int i=0;i<16;i++)
                {
                    Vector3 Edge(int k,float r,float h)
                    {
                        float a=k*Mathf.PI/8;
                        return new Vector3(r*Mathf.Cos(a),h,r*Mathf.Sin(a));
                    }
                    var a=Edge(i,high,height); var b=Edge(i+1,high,height);
                    Quad(slot,Edge(i+1,low,0),Edge(i,low,0),a,b);
                    Rod(slot,a,b,.027f);
                }
            }

            public void Spool(Vector3 c,float radius,float length)
            {
                for(int i=0;i<6;i++)
                {
                    float depth=c.z-length*.5f+i*length/5;
                    float size=(i==0 || i==5)?radius:radius*.70f;
                    Ring(i==0 || i==5?1:5,new Vector3(c.x,c.y,depth),size,(i==0 || i==5)?.023f:.032f);
                }
                for(int i=0;i<3;i++)
                {
                    float a=2*i*Mathf.PI/3;
                    var p=c-Vector3.forward*(length*.5f);
                    Rod(0,p,p+new Vector3(Mathf.Cos(a),Mathf.Sin(a),0)*radius,.018f);
                }
            }

            void Quad(int slot,Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            {
                int n=vertices.Count;
                vertices.Add(offset+rotation*a); vertices.Add(offset+rotation*b); vertices.Add(offset+rotation*c); vertices.Add(offset+rotation*d);
                indices[slot].AddRange(new[]{n,n+1,n+2,n,n+2,n+3});
            }

            public void Panel(int slot,Vector3 center,Vector2 size)
            {
                var x=Vector3.right*size.x*.5f;
                var y=Vector3.up*size.y*.5f;
                Quad(slot,center-x-y,center-x+y,center+x+y,center+x-y);
            }

            public void Rod(int slot,Vector3 a,Vector3 b,float radius)
            {
                var tangent=(b-a).normalized;
                var reference=Mathf.Abs(tangent.z)>.95f?Vector3.up:Vector3.forward;
                var n=Vector3.Cross(tangent,reference).normalized;
                var v=Vector3.Cross(tangent,n);
                for(int i=0;i<6;i++)
                {
                    Vector3 Rim(int k)
                    {
                        float angle=k*Mathf.PI/3f;
                        return radius*(n*Mathf.Cos(angle)+v*Mathf.Sin(angle));
                    }
                    var p=Rim(i); var q=Rim(i+1);
                    Quad(slot,a+p,a+q,b+q,b+p);
                }
            }

            public void Arc(int slot,Vector3 a,Vector3 mid,Vector3 b,float radius)
            {
                var last=a;
                for (int i=1;i<=12;i++)
                {
                    float t=i/12f;
                    var next=Vector3.Lerp(Vector3.Lerp(a,mid,t),Vector3.Lerp(mid,b,t),t);
                    Rod(slot,last,next,radius);
                    last=next;
                }
            }

            public void Ring(int slot,Vector3 center,float radius,float gauge)
            {
                int steps=radius<.25f?8:24;
                Vector3 Point(int i)
                {
                    float angle=i*Mathf.PI/steps;
                    return center+radius*new Vector3(Mathf.Cos(angle),Mathf.Sin(angle),0);
                }
                for(int i=0;i<2*steps;i++) Rod(slot,Point(i),Point(i+1),gauge);
            }

            public void Leaf(int slot,Vector3 a,Vector3 b,float width)
            {
                var side=Vector3.Cross(Vector3.forward,(b-a).normalized)*width;
                var middle=(a+b)*.5f;
                var ridge=middle-Vector3.forward*width*.56f;
                Quad(slot,a,middle+side,b,ridge);
                Quad(slot,a,ridge,b,middle-side);
            }

            public Mesh Create(string name)
            {
                var mesh=new Mesh { name=name };
                mesh.SetVertices(vertices);
                mesh.subMeshCount=indices.Length;
                for(int i=0;i<indices.Length;i++) mesh.SetTriangles(indices[i],i);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}
