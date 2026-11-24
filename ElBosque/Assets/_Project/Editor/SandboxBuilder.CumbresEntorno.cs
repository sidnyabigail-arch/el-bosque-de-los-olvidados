using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Cada ladera conserva sus coordenadas locales. La escala de las vetas y las juntas es métrica.
        sealed class CuSuperficie
        {
            readonly List<Vector3> vertices = new List<Vector3>();
            readonly List<Vector2> flujo = new List<Vector2>();
            readonly List<Vector4> canal = new List<Vector4>();
            readonly List<int>[] indices;
            readonly Material[] materiales;

            public CuSuperficie(params Material[] mats)
            {
                materiales = mats;
                indices = mats.Select(m => new List<int>()).ToArray();
            }

            public int Vertice(Vector3 p, Vector2 uv = default, Vector4 agua = default)
            {
                int i = vertices.Count;
                vertices.Add(p);
                flujo.Add(uv);
                canal.Add(agua);
                return i;
            }

            public void Cara(int a, int b, int c, int slot = 0)
            {
                indices[slot].Add(a);
                indices[slot].Add(b);
                indices[slot].Add(c);
            }

            public void Tri(Vector3 a, Vector3 b, Vector3 c, int slot = 0)
            {
                Cara(Vertice(a), Vertice(b), Vertice(c), slot);
            }

            public void Guarda(Transform padre, string nombre)
            {
                if (vertices.Count == 0) return;
                var limites = new Bounds(vertices[0], Vector3.zero);
                foreach (Vector3 v in vertices) limites.Encapsulate(v);
                Vector3 pivote = limites.center;
                var mesh = new Mesh { name = nombre };
                mesh.SetVertices(vertices.Select(v => v-pivote).ToList());
                mesh.SetUVs(0, vertices.Select((v,i) => canal[i].w>.5f ? new Vector3(flujo[i].y+.5f,0,1) : new Vector3(v.x,v.z,0)).ToList());
                mesh.SetUVs(1, flujo);
                mesh.SetUVs(2, canal);
                mesh.subMeshCount = indices.Length;
                for (int i=0; i<indices.Length; i++) mesh.SetTriangles(indices[i], i);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                var objeto = Group(nombre,padre).gameObject;
                objeto.transform.position=pivote;
                objeto.AddComponent<MeshFilter>().sharedMesh=CumbresGuardaMalla(nombre,mesh);
                objeto.AddComponent<MeshRenderer>().sharedMaterials=materiales;
            }
        }

        static float CuRuido(float x,float z,int semilla)
        {
            return Mathf.PerlinNoise(x+13.47f*semilla,z+.928f*semilla);
        }

        static float CuEje(Vector3 punto,Vector3 a,Vector3 b,out float t)
        {
            Vector2 origen=new Vector2(a.x,a.z), paso=new Vector2(b.x-a.x,b.z-a.z);
            Vector2 delta=new Vector2(punto.x,punto.z)-origen;
            t=Mathf.Clamp01(Vector2.Dot(delta,paso)/Mathf.Max(.0001f,paso.sqrMagnitude));
            return (delta-paso*t).magnitude;
        }

        static bool CuEnPatio(Vector3 p,CumbresPunto[] vertices)
        {
            bool dentro=false;
            for(int i=0,j=vertices.Length-1;i<vertices.Length;j=i++)
            {
                Vector3 a=vertices[i].mundo,b=vertices[j].mundo;
                if((a.z>p.z)!=(b.z>p.z) && p.x<(b.x-a.x)*(p.z-a.z)/(b.z-a.z)+a.x) dentro=!dentro;
            }
            return dentro;
        }

        static float CuSueloNatural(Vector3 p,CumbresPlano plano)
        {
            float lomo = Mathf.Lerp(.6f,4.9f,Mathf.InverseLerp(-18f,58f,p.z));
            float colina = 2.5f*CuRuido(p.x*.072f,p.z*.083f,3)+1.8f*CuRuido(p.x*.16f,p.z*.17f,8);
            float altura=lomo+colina-1.4f+Mathf.Max(0,Mathf.Abs(p.x-8)-20)*.11f;
            float hueco=999, suelo=0;
            foreach(var ruta in plano.rutas)
            {
                for(int i=1; i<ruta.puntos.Length; i++)
                {
                    Vector3 a=ruta.puntos[i-1].mundo,b=ruta.puntos[i].mundo;
                    float d=CuEje(p,a,b,out float t)-ruta.ancho*.5f;
                    if(d>=hueco) continue;
                    hueco=d;
                    suelo=Mathf.Lerp(a.y,b.y,t);
                }
            }
            altura=Mathf.Min(altura, suelo-.16f+Mathf.Max(0,hueco-.33f)*.49f);
            foreach(var terraza in plano.terrazas)
            {
                float d=999;
                var v=terraza.puntos;
                for(int i=0; i<v.Length; i++) d=Mathf.Min(d,CuEje(p,v[i].mundo,v[(i+1)%v.Length].mundo,out _));
                if(CuEnPatio(p,v)) d=0;
                // Se ve la cara de sillería y el risco sigue hasta el lecho bajo la cornisa.
                float pared=terraza.cota-.70f + Mathf.Max(0,d-1f)*.48f;
                altura=Mathf.Min(altura,pared);
            }
            float distancia=999, ancho=0, agua=0;
            for(int i=1; i<plano.cauce.Length; i++)
            {
                var a=plano.cauce[i-1];
                var b=plano.cauce[i];
                float d=CuEje(p,a.mundo,b.mundo,out float t);
                if(d>distancia+.01f) continue;
                distancia=d;
                agua=Mathf.Lerp(a.mundo.y,b.mundo.y,t);
                ancho=Mathf.Lerp(a.ancho,b.ancho,t)*.5f;
            }
            // La sección se prolonga aguas arriba y abajo sin levantar un dique en la punta del cauce.
            float orilla=Mathf.Max(0,distancia-ancho-.56f);
            // El fondo cae detrás del último patio. Al otro lado quedan las sierras nevadas del horizonte.
            float lejania=Mathf.SmoothStep(0,1,Mathf.InverseLerp(54,88,p.z));
            altura-=lejania*16f;
            // El desagüe continúa por una garganta delante de la última poza visible.
            var ultimo=plano.cauce[plano.cauce.Length-1];
            if(p.z < ultimo.mundo.z) {
                float extension=ultimo.mundo.z-p.z;
                float dx=Mathf.Abs(p.x-(ultimo.mundo.x+.047f*extension));
                float poza=ultimo.mundo.y-.55f-extension*.024f;
                altura=Mathf.Min(altura,poza+Mathf.Max(0,dx-1.18f)*1.10f);
            }
            return Mathf.Min(altura,agua-.68f+orilla*(1.12f+.63f*CuRuido(p.x*.27f,p.z*.24f,2)));
        }

        static void CuMontes(Transform raiz)
        {
            var materiales=new[]{
                CumbresMat("Roca azul lejana","73809b"), CumbresMat("Granito a contraluz","626578"),
                CumbresMat("Lajas a la luz","9a969b"), CumbresMat("Nieve a la sombra","aeb9d2"),
                CumbresMat("Nieve en la cresta","e0dce1"), CumbresMat("Nieve al sol","f5e9dd") };
            float[] u={-120,35,152,251,380,484,602,735,890,1020,1150,1290,1404,1510,1665};
            float[] v={-79,-39,18,-32,46,-61,13,-89,-40,37,-77,-32,39,-36,-20};
            for(int k=0;k<u.Length;k++)
            {
                var rng=new System.Random(k+328);
                float z=94+((k*7)%4)*7;
                float dz=z+88.692637f;
                var cima=new Vector3(6.592819f+(u[k]-768f)*dz/3000f,35.631f-(v[k]+480f)*dz/3000f,z);
                float alto=13+(float)rng.NextDouble()*8;
                float ancho=12+(float)rng.NextDouble()*11;
                var s=new CuSuperficie(materiales);
                const int sectores=10;
                Vector3[,] puntos=new Vector3[4,sectores];
                for(int i=0;i<sectores;i++)
                {
                    float a=i*Mathf.PI*2/sectores+(float)rng.NextDouble()*.13f;
                    Vector3 dir=new Vector3(Mathf.Cos(a)*ancho,0,Mathf.Sin(a)*ancho*.69f);
                    float nieve=.17f+.20f*(float)rng.NextDouble();
                    puntos[0,i]=cima+dir*.038f+Vector3.down*(.11f+(float)rng.NextDouble()*.7f);
                    puntos[1,i]=cima+dir*(.18f+nieve*.44f)+Vector3.down*(nieve*alto);
                    puntos[2,i]=cima+dir*(.54f+(float)rng.NextDouble()*.15f)+Vector3.down*(alto*.60f);
                    puntos[3,i]=cima+dir+Vector3.down*alto;
                }
                for(int i=0;i<sectores;i++)
                {
                    int j=(i+1)%sectores;
                    s.Tri(cima,puntos[0,j],puntos[0,i],5);
                    for(int l=0;l<3;l++)
                    {
                        int mat=l==0 ? 3+rng.Next(3) : rng.Next(3);
                        s.Tri(puntos[l,i],puntos[l,j],puntos[l+1,i],mat);
                        s.Tri(puntos[l,j],puntos[l+1,j],puntos[l+1,i],l==0 ? 3+rng.Next(3) : (l==1 && i%4==0 ? 3 : rng.Next(3)));
                    }
                }
                s.Guarda(raiz,"Cumbres_Fondo_Cresta_"+(k+1).ToString("D2"));
            }
        }

        static void CuLaderas(Transform raiz,CumbresPlano plano)
        {
            var mats=new[]{
                CumbresMat("Pradera alta","9b9467","Assets/_Project/Art/Textures/Sumergida/Musgo aldea.png",.39f),CumbresMat("Brezal de altura","928b62","Assets/_Project/Art/Textures/Sumergida/Musgo aldea.png",.39f),
                CumbresMat("Hierba de la umbría","7e835f","Assets/_Project/Art/Textures/Sumergida/Musgo aldea.png",.39f),CumbresMat("Esquisto entre el pasto","9694a7","Assets/_Project/Art/Textures/Sumergida/Risco.png",.38f),
                CumbresMat("Fractura violeta","898798","Assets/_Project/Art/Textures/Sumergida/Risco.png",.38f),CumbresMat("Cara fresca de granito","aaa4ad","Assets/_Project/Art/Textures/Sumergida/Risco.png",.38f) };
            const int partesX=7,partesZ=9,n=12;
            const float paso=1.42f;
            Vector3[,] mundo=new Vector3[partesX*n+1,partesZ*n+1];
            for(int i=0;i<mundo.GetLength(0);i++)
            for(int j=0;j<mundo.GetLength(1);j++)
            {
                float x=-44f+i*paso+.42f*(CuRuido(i*.76f,j*.99f,41)-.5f);
                float z=-35f+j*paso+.42f*(CuRuido(i*.91f,j*1.48f,24)-.5f);
                var p=new Vector3(x,0,z);p.y=CuSueloNatural(p,plano);mundo[i,j]=p;
            }
            for(int row=0;row<partesZ;row++)
            for(int col=0;col<partesX;col++)
            {
                var g=new CuSuperficie(mats);
                for(int i=col*n;i<(col+1)*n;i++)
                for(int j=row*n;j<(row+1)*n;j++)
                {
                    var a=mundo[i,j];var b=mundo[i,j+1];var c=mundo[i+1,j+1];var d=mundo[i+1,j];
                    int ColorCara(Vector3 p,Vector3 q,Vector3 r)
                    {
                        float y=Vector3.Cross(q-p,r-p).normalized.y;
                        float moteado=CuRuido(p.x*.087f,p.z*.095f,9);
                        return (y<.82f ? 3 : 0) + (moteado>.64f ? 2 : moteado>.48f ? 1 : 0);
                    }
                    g.Tri(a,b,c,ColorCara(a,b,c));
                    g.Tri(a,c,d,ColorCara(a,c,d));
                }
                g.Guarda(raiz,"Cumbres_Risco_Ladera_"+col.ToString("00")+"_"+row.ToString("00"));
            }
        }

        static Material CuAguaMaterial()
        {
            const string path="Assets/_Project/Materials/Cumbres/Río de la campanera.mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!mat){
                var shader=Shader.Find("ElBosque/Agua");
                if(!shader) throw new InvalidOperationException("Falta el shader pintado del río de Valdara.");
                mat=new Material(shader);
                AssetDatabase.CreateAsset(mat,path);
            }
            mat.SetColor("_BaseColor",CumbresColor("678a92"));
            mat.SetColor("_DeepColor",CumbresColor("3a637a"));
            mat.SetColor("_DarkColor",CumbresColor("355564"));
            mat.SetColor("_CrestColor",CumbresColor("96c1ce"));
            mat.SetColor("_FoamColor",CumbresColor("d5e3e3"));
            mat.SetFloat("_FlowSpeed",.29f);
            mat.SetFloat("_CascadeSpeed",2.2f);
            mat.SetFloat("_BankFoam",.11f);
            mat.SetFloat("_Sparkle",.26f);
            EditorUtility.SetDirty(mat);
            return mat;
        }

        static void CuRio(Transform raiz,CumbresPlano plano)
        {
            var agua=CuAguaMaterial();
            float distancia=0;
            Vector3 Lado(int i)
            {
                for(int k=1;k<plano.cauce.Length;k++)
                {
                    int antes=Mathf.Max(0,i-k),despues=Mathf.Min(plano.cauce.Length-1,i+k);
                    Vector3 delta=plano.cauce[despues].mundo-plano.cauce[antes].mundo;
                    if(new Vector2(delta.x,delta.z).sqrMagnitude>.08f)
                        return new Vector3(-delta.z,0,delta.x).normalized;
                }
                return Vector3.right;
            }
            for(int i=1;i<plano.cauce.Length;i++)
            {
                var a=plano.cauce[i-1];var b=plano.cauce[i];
                Vector3 eje=b.mundo-a.mundo;
                float longitud=eje.magnitude;
                float caida=Mathf.Clamp01(-eje.normalized.y);
                bool cascada=b.tipo=="caida";
                var g=new CuSuperficie(agua);
                const int divisiones=6;
                for(int j=0;j<=1;j++) {
                    var q=j==0?a:b;Vector3 lado=Lado(i-1+j);
                    for(int k=0;k<=divisiones;k++) {
                        float f=k/(float)divisiones-.5f;
                        Vector3 punto=q.mundo+lado*(q.ancho*f);
                        float y=.035f*(1-4*f*f)*(cascada?.4f:1);
                        punto.y+=y;
                        g.Vertice(punto,new Vector2(distancia+j*longitud,f),new Vector4(q.ancho,q.ancho,caida,1));
                    }
                }
                for(int k=0;k<divisiones;k++) {
                    int a0=k,b0=divisiones+1+k;
                    g.Cara(a0,a0+1,b0);g.Cara(a0+1,b0+1,b0);
                }
                g.Guarda(raiz,(cascada?"Cumbres_Cascada_":"Cumbres_Cauce_")+i.ToString("D2"));
                distancia+=longitud;
            }
        }

        static void CumbresEntorno(Transform mundo,CumbresPlano plano)
        {
            var sierra=Group("Sierras y laderas",mundo);
            CuMontes(sierra);
            CuLaderas(sierra,plano);
            CuRio(Group("Río de las cinco caídas",mundo),plano);
        }
    }
}
