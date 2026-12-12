using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Regions.Archive
{
    /// <summary>Utillaje de los oficios del Subbosque. Comparte los materiales de los edificios.</summary>
    public sealed class ArchiveWorkrooms : MonoBehaviour
    {
        readonly List<Vector3> points = new();
        readonly List<List<int>> triangles = new();
        readonly List<Material> colors = new();
        Mesh model;
        Matrix4x4 pose=Matrix4x4.identity;
        Dictionary<string, Material> palette;
        const string Wood="MaderaTallada", Chestnut="MaderaAvellana", Dark="TroncoArchivo", Brass="LatonArchivo";
        const string Linen="TejidoCrudo", Red="TelaGranate", Gold="CristalAmbar", Iron="HierroForja";
        const string Paper="PapelArchivo", Sage="HojaSalvia", Purple="LomoIndigo", Clay="CalRosa";

        public static void Build(Transform town)
        {
            var lookup=new Dictionary<string, Material>();
            foreach(var renderer in town.GetComponentsInChildren<MeshRenderer>(true))
                foreach(var mat in renderer.sharedMaterials)
                    if(mat) lookup[mat.name]=mat;
            void Place(string house,string title,System.Action<ArchiveWorkrooms> furnish)
            {
                var room=town.Find(house);
                if(!room || room.Find(title)) return;
                var root=new GameObject(title).transform;
                root.SetParent(room,false);
                var art=root.gameObject.AddComponent<ArchiveWorkrooms>();
                art.palette=lookup;
                furnish(art);
                art.Finish(title);
            }
            Place("Archivo_De_Piedra","Archivo de los tres testigos",r=>r.Ledger());
            Place("Casa_De_La_Fotografia","Laboratorio de copias al sol",r=>r.Photograph());
            Place("Casa_Del_Mercado","Despensa de las familias",r=>r.Pantry());
            Place("Taller_De_Nara","Banco de afinación de Nara",r=>r.Foundry());
        }

        int Slot(string pigment)
        {
            if(!palette.TryGetValue("Arquitectura "+pigment,out var mat))
            {
                foreach(var entry in palette)
                    if(entry.Key.EndsWith(pigment,System.StringComparison.Ordinal)){mat=entry.Value;break;}
                if(!mat) mat=GetComponentInParent<MeshRenderer>().sharedMaterial;
            }
            int index=colors.IndexOf(mat);
            if(index>=0) return index;
            colors.Add(mat); triangles.Add(new List<int>()); return colors.Count-1;
        }

        void Face(string pigment,params Vector3[] polygon)
        {
            int group=Slot(pigment);
            int index=points.Count;
            foreach(var point in polygon) points.Add(pose.MultiplyPoint3x4(point));
            for(int i=1;i<polygon.Length-1;i++)
            {triangles[group].Add(index); triangles[group].Add(index+i); triangles[group].Add(index+i+1);}
        }

        void Block(Vector3 at, Vector3 size, string pigment, Quaternion rotation)
        {
            Vector3 P(float x,float y,float z)=>at+rotation*Vector3.Scale(size,new Vector3(x,y,z))*.5f;
            Face(pigment,P(-1,-1,1),P(1,-1,1),P(1,1,1),P(-1,1,1));
            Face(pigment,P(1,-1,-1),P(-1,-1,-1),P(-1,1,-1),P(1,1,-1));
            Face(pigment,P(-1,-1,-1),P(-1,-1,1),P(-1,1,1),P(-1,1,-1));
            Face(pigment,P(1,-1,1),P(1,-1,-1),P(1,1,-1),P(1,1,1));
            Face(pigment,P(-1,1,1),P(1,1,1),P(1,1,-1),P(-1,1,-1));
            Face(pigment,P(-1,-1,-1),P(1,-1,-1),P(1,-1,1),P(-1,-1,1));
        }
        void Box(float x,float y,float z,float w,float h,float d,string mat)
            =>Block(new Vector3(x,y,z),new Vector3(w,h,d),mat,Quaternion.identity);

        void Rod(Vector3 p,Vector3 q,float width,float depth,string mat)
            =>Block((p+q)*.5f,new Vector3(width,depth,Vector3.Distance(p,q)),mat,Quaternion.FromToRotation(Vector3.forward,q-p));

        void Turn(Vector3 origin, string mat, params Vector2[] contour)
        {
            Vector3 Ring(int i,Vector2 v)
            {
                float a=i*Mathf.PI/8;
                return origin+new Vector3(Mathf.Cos(a)*v.x,v.y,Mathf.Sin(a)*v.x);
            }
            for(int i=0;i<16;i++)
            {
                for(int j=1;j<contour.Length;j++)
                    Face(mat,Ring(i,contour[j-1]),Ring(i,contour[j]),Ring(i+1,contour[j]),Ring(i+1,contour[j-1]));
                var last=contour[contour.Length-1];
                Face(mat,Ring(i+1,last),Ring(i,last),origin+Vector3.up*last.y);
            }
        }
        void Glow(Vector3 at,Color tint,float range,float power)
        {
            var lamp=new GameObject("Luz de trabajo").AddComponent<Light>();
            lamp.transform.SetParent(transform,false); lamp.transform.localPosition=at;
            lamp.type=LightType.Point; lamp.color=tint; lamp.range=range; lamp.intensity=power;
            lamp.shadows=LightShadows.None;
        }

        // Cortina de rayas con pliegues ondulados y bajo desigual. Siempre cuelga del fondo.
        void Hanging(float x,float y,float z,float w,float h,string ground,string stripe)
        {
            Vector3 Thread(int i,float t)
            {
                float u=i/24f;
                return new Vector3(x+w*(u-.5f),y-h*t+.013f*t*Mathf.Cos(u*18),
                    z+.037f*Mathf.Cos(u*8*Mathf.PI)*(1+t*.32f));
            }
            float[] hems={0,.078f,.105f,.84f,.865f,.921f,.952f,1};
            for(int i=0;i<24;i++)
                for(int j=1;j<hems.Length;j++)
                {
                    string mat=j==2||j==4||j==6 ? stripe:ground;
                    Face(mat,Thread(i,hems[j-1]),Thread(i+1,hems[j-1]),Thread(i+1,hems[j]),Thread(i,hems[j]));
                }
            Rod(new Vector3(x-w*.55f,y+.03f,z),new Vector3(x+w*.55f,y+.03f,z),.046f,.046f,Brass);
        }

        void Bottle(Vector3 at,float size,string mat)
        {
            Turn(at,mat,new(.053f*size,0),new(.064f*size,.026f*size),new(.065f*size,.155f*size),
                new(.034f*size,.18f*size),new(.030f*size,.239f*size),new(.038f*size,.25f*size));
            Turn(at+Vector3.up*.25f*size,Chestnut,new(.031f*size,0),new(.034f*size,.026f*size));
            Box(at.x,at.y+.10f*size,at.z-.058f*size,.069f*size,.069f*size,.009f,Paper);
        }

        void Print(float x,float y,float z,float w,float h,int variant)
        {
            Box(x,y,z,w,h,.012f,Paper);
            Box(x,y+.009f,z-.008f,w*.83f,h*.75f,.009f,variant==1?"PiedraMalva":"HojaSepia");
            float zf=z-.015f;
            // Cada silueta tiene orejas, hocico, lomo y cola distintos. La composición
            // está en el papel y sigue leyéndose al bajar de resolución.
            void Ink(params Vector2[] polygon)
            {
                var vertices=new Vector3[polygon.Length];
                for(int i=0;i<vertices.Length;i++)
                    vertices[i]=new Vector3(x+polygon[i].x*w,y+polygon[i].y*h,zf);
                Face(Dark,vertices);
                System.Array.Reverse(vertices);
                Face(Dark,vertices);
            }
            if(variant==1)
            {
                Ink(new(-.38f,-.24f),new(-.17f,.08f),new(.02f,-.07f),new(.16f,.18f),new(.39f,-.24f));
                return;
            }
            float k=variant==2 ? -.13f:.07f;
            Ink(new(k-.22f,-.23f),new(k-.17f,-.045f),new(k-.062f,.047f),new(k+.065f,-.02f),new(k+.105f,-.23f));
            Ink(new(k-.087f,.035f),new(k-.115f,.235f),new(k-.022f,.16f),new(k+.077f,.248f),new(k+.09f,.1f),new(k+.13f,.065f),new(k+.045f,-.038f));
            Ink(new(k-.15f,-.195f),new(k-.28f,-.138f),new(k-.35f,.02f),new(k-.34f,-.147f),new(k-.24f,-.227f));
        }

        void Photograph()
        {
            // La cámara mira desde el acceso lateral al banco de revelado, cerca de +Z.
            for(int i=0;i<14;i++)
            {
                float x=-1.22f+i*.18f;
                Box(x,.33f,1.412f,.173f,.62f,.026f,i%3==1?Chestnut:Wood);
            }
            Box(0,.66f,1.391f,2.52f,.072f,.045f,Chestnut);
            foreach(float x in new[]{-1.21f,.08f,1.18f}) Box(x,1.21f,1.39f,.072f,1.02f,.057f,Dark);
            Hanging(.86f,1.77f,1.318f,.56f,1.06f,Red,Clay);
            // En los tres marcos antiguos: sustituye las siluetas ovales con positivos de papel.
            pose=Matrix4x4.TRS(new Vector3(-1.118f,0,0),Quaternion.Euler(0,-90,0),Vector3.one);
            Print(-.672f,1.070f,0,.329f,.298f,0);
            Print(-.064f,.960f,0,.246f,.219f,1);
            Print(.480f,1.180f,0,.283f,.239f,2);
            pose=Matrix4x4.identity;
            // Archivo de negativos sobre la pared derecha y marcos de copias al secado.
            Vector3 a=new(-1.19f,1.58f,1.228f), b=new(.65f,1.64f,1.228f);
            for(int i=0;i<12;i++)
            {
                Vector3 Cable(float u)=>Vector3.Lerp(a,b,u)-Vector3.up*(.11f*Mathf.Sin(Mathf.PI*u));
                Rod(Cable(i/12f),Cable((i+1)/12f),.012f,.012f,Dark);
            }
            for(int i=0;i<5;i++)
            {
                float u=.10f+i*.194f,x=Mathf.Lerp(a.x,b.x,u),top=Mathf.Lerp(a.y,b.y,u)-.11f*Mathf.Sin(Mathf.PI*u);
                float h=i%2==0?.295f:.225f,w=i%2==0?.225f:.267f;
                Print(x,top-h*.5f-.012f,1.213f,w,h,i%3);
                Box(x,top-.014f,1.195f,.023f,.067f,.026f,Chestnut);
            }
            Box(-.55f,.877f,1.34f,1.18f,.048f,.20f,Chestnut);
            for(int i=0;i<5;i++)
                Bottle(new Vector3(-1.008f+i*.175f,.902f,1.30f),.68f+(i%3)*.12f,i%2==0?"CristalAmbar":"LomoOliva");
            // Farol de laboratorio con postigos granates.
            Vector3 lamp=new(.85f,.81f,1.134f);
            Turn(lamp,Brass,new(.089f,0),new(.11f,.038f),new(.073f,.059f));
            Turn(lamp+Vector3.up*.060f,"RojoManzana",new(.079f,0),new(.079f,.18f));
            Turn(lamp+Vector3.up*.239f,Dark,new(.112f,0),new(.043f,.076f));
            Glow(new Vector3(.81f,1.10f,.98f),new Color(1,.47f,.30f),2.85f,2.1f);
            Glow(new Vector3(-.85f,1.32f,.49f),new Color(1,.83f,.60f),2.1f,1.35f);
        }
        void Sack(Vector3 basePoint,float size,string mat)
        {
            Vector2 P(float x,float y)=>new(x*size,y*size);
            Turn(basePoint,mat,P(.13f,0),P(.165f,.06f),P(.173f,.15f),P(.158f,.24f),P(.111f,.298f),P(.061f,.32f),P(.084f,.356f));
            Turn(basePoint+Vector3.up*.31f*size,Chestnut,P(.068f,0),P(.068f,.02f));
            Box(basePoint.x,basePoint.y+.175f*size,basePoint.z-.162f*size,.094f*size,.086f*size,.012f,Paper);
        }
        void Pantry()
        {
            // La estantería original discurre junto al muro occidental, a dos alturas.
            for(int i=0;i<4;i++)
            {
                Sack(new Vector3(-1.38f,.507f,-.82f+i*.37f),.75f+(i%2)*.16f,i%2==0?Linen:Sage);
                Bottle(new Vector3(-1.38f,1.038f,-.90f+i*.26f),1.03f+(i%2)*.11f,i%2==0?"LomoOliva":Clay);
            }
            float cx=.16f, cz=1.47f;
            // Almacén de cosecha. Las cajas están separadas del acceso lateral de servicio.
            foreach(float x in new[]{cx-.78f,cx+.78f})
                foreach(float z in new[]{cz-.20f,cz+.20f}) Box(x,.29f,z,.077f,.58f,.076f,Wood);
            Box(cx,.58f,cz,1.69f,.075f,.52f,Chestnut);
            for(int i=0;i<3;i++)
            {
                float x=cx-.53f+i*.53f;
                Box(x,.644f,cz,.49f,.04f,.39f,Wood);
                foreach(float dz in new[]{-.19f,.19f})
                {
                    Box(x,.729f,cz+dz,.49f,.116f,.024f,Chestnut);
                    Box(x,.793f,cz+dz,.49f,.026f,.024f,Wood);
                }
                foreach(float dx in new[]{-.236f,.236f}) Box(x+dx,.717f,cz,.026f,.137f,.40f,Wood);
                for(int j=0;j<9;j++)
                {
                    var at=new Vector3(x+(j%3-1)*.128f,.714f+(j%2)*.025f,cz+(j/3-1)*.108f);
                    string fruit=i==0?"RojoManzana":i==1?"PeraVerde":"ManzanaOro";
                    Turn(at,fruit,new(.038f,0),new(.064f,.041f),new(.058f,.082f),new(.027f,.10f));
                    Rod(at+Vector3.up*.096f,at+new Vector3(.012f,.12f,0),.008f,.008f,Dark);
                }
                Box(x,.723f,cz-.210f,.105f,.066f,.01f,Paper);
            }
            Hanging(.62f,1.88f,1.72f,.76f,.855f,Sage,Linen);
            for(int i=0;i<3;i++)
            {
                float x=-.94f+i*.27f;
                Rod(new Vector3(x,1.86f,1.72f),new Vector3(x,1.42f,1.65f),.014f,.018f,Chestnut);
                for(int j=0;j<5;j++)
                {
                    float a=j%2==0?-.05f:.05f;
                    Rod(new Vector3(x,1.63f-j*.056f,1.65f),new Vector3(x+a,1.54f-j*.056f,1.62f),
                        .044f,.019f,i==1?"HojaSepia":Sage);
                }
            }
            Box(-.57f,1.91f,1.74f,1.23f,.066f,.065f,Wood);
            Glow(new Vector3(-.50f,1.28f,.72f),new Color(1,.82f,.63f),2.6f,1.8f);
        }

        void Bell(Vector3 at,float scale,string mat)
        {
            Vector2 P(float r,float h)=>new(r*scale,h*scale);
            Turn(at,mat,P(.14f,0),P(.153f,.024f),P(.119f,.053f),P(.10f,.113f),
                P(.09f,.204f),P(.066f,.235f),P(.033f,.248f));
            Turn(at+Vector3.up*.25f*scale,Iron,P(.023f,0),P(.021f,.044f));
            Turn(at-Vector3.up*.033f*scale,Iron,P(.026f,0),P(.034f,.022f),P(.018f,.054f));
        }
        void Foundry()
        {
            // La mordaza jugable ocupa el medio del banco; las campanas se suspenden detrás.
            Box(0,.93f,1.51f,1.49f,.66f,.056f,Dark);
            for(int i=0;i<9;i++)
                Box(-.65f+i*.16f,.93f,1.469f,.150f,.612f,.023f,i%3==0?Wood:Chestnut);
            Box(0,1.246f,1.411f,1.55f,.073f,.085f,Dark);
            for(int i=0;i<3;i++)
            {
                float x=-.52f+i*.35f, k=1.10f-i*.20f,baseY=.735f+i*.063f;
                Bell(new Vector3(x,baseY,1.27f),k,Brass);
                Rod(new Vector3(x,1.23f,1.407f),new Vector3(x,baseY+.28f*k,1.27f),.014f,.014f,Iron);
            }
            for(int i=0;i<3;i++)
            {
                float x=.28f+i*.116f;
                Rod(new Vector3(x,.67f,1.408f),new Vector3(x+.025f,1.07f,1.408f),.027f,.024f,Iron);
                Box(x,.72f,1.397f,.046f,.155f,.044f,Chestnut);
                Box(x+.022f,1.055f,1.395f,.086f,.044f,.034f,Brass);
            }
            // Trapo de taller: una sola banda cae desde el extremo del banco fijo.
            Hanging(-.50f,.525f,.99f,.31f,.33f,Red,Linen);
            Glow(new Vector3(-.40f,1.10f,.78f),new Color(1,.66f,.33f),2.03f,2.10f);
        }

        void Ledger()
        {
            // El archivo de dos pisos tiene una escalera en U. La carpintería se encastra
            // en el paño trasero, detrás de las baldas que ya forman parte de la malla.
            // La mampostería interior llega a z=1.09 por el retranqueo del rellano.
            pose=Matrix4x4.Translate(new Vector3(0,0,-.31f));
            for(int i=0;i<18;i++)
                Box(-1.19f+i*.14f,2.07f,1.36f,.134f,2.68f,.032f,i%4==0?Chestnut:Wood);
            foreach(float x in new[]{-1.24f,1.24f})
            {
                Box(x,2.06f,1.30f,.108f,2.72f,.101f,Dark);
                foreach(float y in new[]{.75f,1.50f,2.56f,3.33f}) Box(x,y,1.287f,.152f,.090f,.141f,Chestnut);
            }
            Box(0,2.49f,1.283f,2.45f,.080f,.090f,Dark);
            Box(0,3.38f,1.282f,2.49f,.079f,.089f,Dark);
            pose=Matrix4x4.identity;
            for(int i=0;i<12;i++)
            {
                float x=3.0344f*(.206f+i*.047f-.5f);
                foreach(float y in new[]{2.70f,3.12f})
                {
                    // La estantería empieza tras el rellano: z(v=.866) = .943 m.
                    float center=y+.127f+(i%3)*.013f;
                    Box(x,center,.934f,.071f,.042f,.012f,Paper);
                    Box(x,center-.001f,.925f,.039f,.007f,.008f,Dark);
                }
            }
            // Tres testigos conservados en paneles: gavilla, bisagra y hoja.
            pose=Matrix4x4.Translate(new Vector3(0,0,-.31f));
            for(int i=0;i<3;i++)
            {
                float x=-.64f+i*.64f;
                Box(x,1.91f,1.318f,.46f,.64f,.08f,Dark);
                Box(x,1.91f,1.264f,.405f,.575f,.03f,i==0?Red:i==1?Purple:"LomoOliva");
                Box(x,1.697f,1.235f,.187f,.064f,.017f,Paper);
                if(i==0)
                {
                    for(int j=0;j<5;j++)
                        Rod(new Vector3(x+(j-2)*.016f,1.77f,1.230f),new Vector3(x+(j-2)*.055f,2.09f-.017f*Mathf.Abs(j-2),1.230f),.021f,.014f,Brass);
                    Box(x,1.88f,1.216f,.102f,.029f,.016f,Linen);
                }
                else if(i==1)
                {
                    Box(x,1.96f,1.225f,.211f,.052f,.023f,Brass);
                    Box(x,1.94f,1.222f,.052f,.236f,.032f,Brass);
                    Box(x,1.97f,1.20f,.067f,.07f,.026f,Iron);
                }
                else
                {
                    Rod(new Vector3(x-.084f,1.81f,1.229f),new Vector3(x+.068f,2.09f,1.229f),.021f,.02f,Brass);
                    for(int j=0;j<4;j++) {
                        float t=j*.053f;
                        Rod(new Vector3(x-.055f+t*.5f,1.86f+t,1.23f),
                            new Vector3(x-.055f+t*.5f+(j%2==0?.092f:-.069f),1.93f+t,1.23f),.044f,.012f,Brass);
                    }
                }
            }
            pose=Matrix4x4.identity;
            Glow(new Vector3(-.11f,2.56f,.73f),new Color(1,.80f,.52f),2.73f,1.58f);
        }

        void Finish(string title)
        {
            model=new Mesh{name=title};
            model.SetVertices(points);
            model.subMeshCount=colors.Count;
            for(int i=0;i<colors.Count;i++) model.SetTriangles(triangles[i],i);
            model.RecalculateNormals(); model.RecalculateBounds();
            gameObject.AddComponent<MeshFilter>().sharedMesh=model;
            gameObject.AddComponent<MeshRenderer>().sharedMaterials=colors.ToArray();
            points.Clear(); triangles.Clear(); colors.Clear(); palette=null;
        }
        void OnDestroy(){if(model) Destroy(model);}
    }
}
