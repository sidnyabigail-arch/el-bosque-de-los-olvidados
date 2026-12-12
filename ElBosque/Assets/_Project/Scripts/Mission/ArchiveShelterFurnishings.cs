using System;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Regions.Archive
{
    /// <summary>Alacena en el fondo del zaguán oriental. El hueco central permite seguir entrando.</summary>
    public sealed class ArchiveShelterFurnishings : MonoBehaviour
    {
        readonly List<Vector3> vertices = new();
        readonly List<List<int>> faces = new();
        readonly List<Material> used = new();
        Mesh mesh;

        public static void Build(Transform house, float middle, float width, float front, float sign, Material[] palette)
        {
            var root = new GameObject("Alacena de los desplazados").transform;
            root.SetParent(house, false);
            root.localPosition = new Vector3(middle, 0, front - sign * .666f);
            root.localRotation = Quaternion.Euler(0, sign < 0 ? 180 : 0, 0);
            root.gameObject.AddComponent<ArchiveShelterFurnishings>().Construct(width, palette);
        }

        void Construct(float width, Material[] palette)
        {
            int Slot(string name)
            {
                var mat = Array.Find(palette, m => m && m.name.Contains(name));
                if (!mat) mat = palette[0];
                int index = used.IndexOf(mat);
                if (index >= 0) return index;
                used.Add(mat);
                faces.Add(new List<int>());
                return used.Count - 1;
            }
            int oak = Slot("MaderaTallada"), birch = Slot("MaderaAvellana"), walnut = Slot("TroncoArchivo");
            int brass = Slot("LatonArchivo"), amber = Slot("CristalAmbar"), iron = Slot("HierroForja");
            int stone = Slot("PiedraMalva"), cream = Slot("PiedraClaraArchivo");
            float side = width * .5f;
            // Lambrín vertical, con una balda corrida que remata el banco de provisiones.
            for (int i = 0; i < 12; i++)
                Box(-side + width * (i + .5f) / 12, .79f, .008f, width / 12 - .008f, 1.53f, .016f,
                    i % 4 == 1 ? birch : oak);
            foreach (float x in new[]{-side+.035f, side-.035f})
                Box(x,.80f,.032f,.063f,1.61f,.055f,walnut);
            Box(0,1.52f,.04f,width-.06f,.075f,.065f,walnut);
            Box(0,.45f,.095f,width-.11f,.055f,.19f,birch);
            Box(0,.405f,.14f,width-.11f,.043f,.046f,walnut);
            float left = -side + .12f;
            // Una garrafa de cerámica vidriada, dos escudillas y un bote tapado.
            Vessel(left+.08f,.479f,.106f,stone,
                (.052f,0),(.071f,.045f),(.079f,.136f),(.065f,.192f),(.033f,.218f),(.033f,.259f),(.043f,.262f),(.043f,.278f));
            Vessel(left+.08f,.756f,.106f,birch,(.030f,0),(.034f,.017f));
            for (int i=0; i<2; i++)
                Vessel(left+.25f,.478f+i*.026f,.107f,cream,(.032f,0),(.069f,.04f),(.067f,.051f),(.055f,.05f),(.038f,.029f));
            float right = side-.19f;
            Vessel(right,.478f,.096f,cream,(.060f,0),(.075f,.035f),(.074f,.124f),(.064f,.137f));
            Vessel(right,.614f,.096f,oak,(.074f,0),(.074f,.014f),(.058f,.023f));
            // Casillero de raciones: sobres cosidos y tarjas de latón en tres cajones.
            float rackWidth=width*.46f, rackX=side-.09f-rackWidth*.5f;
            for (int r=0;r<2;r++)
                Box(rackX,.88f+r*.29f,.064f,rackWidth,.035f,.126f,birch);
            for (int j=0;j<=3;j++)
                Box(rackX-rackWidth*.5f+j*rackWidth/3,1.02f,.061f,.022f,.30f,.118f,walnut);
            for (int j=0;j<3;j++)
            {
                float x=rackX+rackWidth*((j+.5f)/3-.5f);
                Box(x,.957f,.106f,rackWidth/3-.033f,.118f,.042f,oak);
                Box(x,.959f,.131f,.064f,.020f,.007f,brass);
                Box(x-.012f,1.050f,.076f,rackWidth/3-.057f,.089f,.024f,cream);
            }
            // Farol sobre ménsula: camisa octogonal, cuatro montantes y faldón de chapa plegada.
            float lx=left+.11f;
            Box(lx,1.35f,.101f,.032f,.035f,.19f,iron);
            Box(lx,1.275f,.18f,.018f,.14f,.018f,brass);
            Vessel(lx, .865f,.174f,iron,(.062f,0),(.104f,.028f),(.104f,.047f),(.080f,.057f));
            Vessel(lx, .921f,.174f,amber,(.071f,0),(.071f,.165f),(.061f,.189f));
            for (int i=0;i<4;i++)
            {
                float a=(i+.5f)*Mathf.PI*.5f;
                Box(lx+.073f*Mathf.Cos(a),1.012f,.174f+.073f*Mathf.Sin(a),.012f,.183f,.012f,iron);
            }
            Vessel(lx,1.095f,.174f,iron,(.105f,0),(.105f,.019f),(.04f,.078f),(.027f,.102f));
            var lamp = new GameObject("Mecha de la alacena").transform;
            lamp.SetParent(transform,false);
            lamp.localPosition=new Vector3(lx,1.015f,.29f);
            var light=lamp.gameObject.AddComponent<Light>();
            light.type=LightType.Point;
            light.color=new Color(1f,.73f,.43f);
            light.range=1.08f;
            light.intensity=1.45f;
            light.shadows=LightShadows.None;

            mesh = new Mesh { name = "Carpintería y menaje del refugio" };
            mesh.SetVertices(vertices);
            mesh.subMeshCount=used.Count;
            for(int i=0;i<faces.Count;i++) mesh.SetTriangles(faces[i],i);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            gameObject.AddComponent<MeshRenderer>().sharedMaterials=used.ToArray();
            vertices.Clear();
            faces.Clear();
            used.Clear();
        }

        void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, int mat)
        {
            int n=vertices.Count;
            vertices.Add(a); vertices.Add(b); vertices.Add(c); vertices.Add(d);
            var f=faces[mat];
            f.Add(n); f.Add(n+1); f.Add(n+2);
            f.Add(n); f.Add(n+2); f.Add(n+3);
        }

        void Box(float x,float y,float z,float width,float height,float depth,int mat)
        {
            Vector3 center=new(x,y,z), h=new(width*.5f,height*.5f,depth*.5f);
            Vector3 A(int i,int j,int k) => center+Vector3.Scale(h,new Vector3(i,j,k));
            Quad(A(-1,-1,1),A(1,-1,1),A(1,1,1),A(-1,1,1),mat);
            Quad(A(1,-1,-1),A(-1,-1,-1),A(-1,1,-1),A(1,1,-1),mat);
            Quad(A(1,-1,1),A(1,-1,-1),A(1,1,-1),A(1,1,1),mat);
            Quad(A(-1,-1,-1),A(-1,-1,1),A(-1,1,1),A(-1,1,-1),mat);
            Quad(A(-1,1,1),A(1,1,1),A(1,1,-1),A(-1,1,-1),mat);
            Quad(A(-1,-1,-1),A(1,-1,-1),A(1,-1,1),A(-1,-1,1),mat);
        }

        void Vessel(float x,float y,float z,int mat,params (float radius,float height)[] profile)
        {
            Vector3 At(int i,int p)
            {
                float a=i*Mathf.PI/6f;
                return new Vector3(x+profile[p].radius*Mathf.Cos(a),y+profile[p].height,z+profile[p].radius*Mathf.Sin(a));
            }
            int top=profile.Length-1;
            for(int i=0;i<12;i++)
            {
                for(int p=0;p<top;p++) Quad(At(i,p),At(i,p+1),At(i+1,p+1),At(i+1,p),mat);
                int n=vertices.Count;
                vertices.Add(At(i+1,top)); vertices.Add(At(i,top)); vertices.Add(new Vector3(x,y+profile[top].height,z));
                faces[mat].Add(n); faces[mat].Add(n+1); faces[mat].Add(n+2);
            }
        }

        void OnDestroy() { if(mesh) Destroy(mesh); }
    }
}
