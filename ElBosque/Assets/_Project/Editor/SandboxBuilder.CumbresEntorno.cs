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

            public void Guarda(Transform padre, string nombre, List<Vector3> normales=null)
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
                if(normales==null) mesh.RecalculateNormals();
                else mesh.SetNormals(normales);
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
                // Los patios reposan en una cornisa natural. Dos hombros con salientes
                // oblicuos descienden a la quebrada y dejan libre el plano de sus peldaños.
                if(d<5.3f)
                {
                    float veta=CuRuido(p.x*.43f,p.z*.27f,9);
                    float franja=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.25f,5.3f,d));
                    float escarpe=terraza.cota-.65f-.29f*d
                        -.66f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(.9f+veta,1.48f+veta,d))
                        -.60f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(2.7f+veta,3.13f+veta,d));
                    escarpe=Mathf.Min(escarpe,suelo-.21f+Mathf.Max(0,hueco-.30f)*.65f);
                    altura=Mathf.Lerp(altura,Mathf.Max(altura,escarpe),franja);
                }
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
            altura=Mathf.Min(altura,agua-.68f+orilla*(1.12f+.63f*CuRuido(p.x*.27f,p.z*.24f,2)));
            // La senda de la gruta y la entrada son caminos de tierra firme. Su terraplén llega a los
            // cantos incluso en la curva que sale de cuadro; la garganta sigue libre por el centro.
            float bordeSenda=float.PositiveInfinity,rasante=0;
            foreach(var ruta in plano.rutas)
            {
                if(ruta.id!="r14" && ruta.id!="r01") continue;
                for(int i=1;i<ruta.puntos.Length;i++)
                {
                    var a=ruta.puntos[i-1].mundo;var b=ruta.puntos[i].mundo;
                    float d=CuEje(p,a,b,out float t)-ruta.ancho*.5f;
                    if(d>=bordeSenda)continue;
                    bordeSenda=d;rasante=Mathf.Lerp(a.y,b.y,t);
                }
            }
            if(bordeSenda<4f)
            {
                // La tierra que se ve bajo los pies forma parte de la montaña. Entre el ancho
                // pisable y el talud quedan un arcén de cantos y una caída continua a la cota natural.
                float transicion=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.34f,3.85f,bordeSenda));
                float hombro=Mathf.Max(0,bordeSenda-.16f);
                float bombeo=hombro*(.08f+.14f*CuRuido(p.x*.67f,p.z*.63f,8));
                altura=Mathf.Lerp(rasante-.016f-bombeo,altura,transicion);
            }
            // La primera ménsula oeste sale a ras de la cuesta. La cavidad tiene el ancho real
            // del tablero y vuelve al terreno dentro de la roca maciza que recibe sus anclajes.
            var tabla=Array.Find(plano.colocaciones,c=>c.id=="tabla_oeste_1");
            if(tabla!=null && Mathf.Abs(p.x-tabla.mundo.x)<4f && Mathf.Abs(p.z-tabla.mundo.z)<4f)
            {
                Vector3 tamano=Array.Find(plano.piezas,f=>f.id==tabla.pieza).tamano;
                Vector3 local=Quaternion.Euler(0,-tabla.giroY,0)*(p-tabla.mundo);
                float frente=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(tamano.z*.5f+.4f,tamano.z*.5f+1.9f,-local.z));
                float lado=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(tamano.x*.5f+.25f,tamano.x*.5f+1.4f,Mathf.Abs(local.x)));
                float fondo=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(tamano.z*.2f,tamano.z*.2f+1.6f,local.z));
                float cota=tabla.mundo.y-tamano.y*.89f;
                altura=Mathf.Lerp(altura,Mathf.Min(altura,cota),frente*lado*fondo);
            }
            return CuCabeceraDelManantial(p,plano,altura);
        }

        static Material CuMaterialDeLadera()
        {
            const string ruta="Assets/_Project/Materials/Cumbres/Hierbas y vetas de la ladera.mat";
            var shader=Shader.Find("ElBosque/Cumbres/Ladera pintada");
            if(!shader) throw new InvalidOperationException("No se importó el shader de la ladera de Cumbres.");
            Texture2D Textura(string nombre)
            {
                var textura=AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas+nombre+".png");
                if(!textura) throw new InvalidOperationException("La ladera necesita la textura "+nombre);
                return textura;
            }
            var datosDistancia=(TextureImporter)AssetImporter.GetAtPath(CuDirectorioTexturas+"Huella del camino.png");
            if(datosDistancia.sRGBTexture || datosDistancia.wrapMode!=TextureWrapMode.Clamp)
            {
                datosDistancia.sRGBTexture=false;
                datosDistancia.wrapMode=TextureWrapMode.Clamp;
                datosDistancia.textureCompression=TextureImporterCompression.Uncompressed;
                datosDistancia.SaveAndReimport();
            }
            var hierbas=Textura("Tomillo de la ladera");
            var vetas=Textura("Vetas del risco");
            var mat=AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if(!mat){mat=new Material(shader);AssetDatabase.CreateAsset(mat,ruta);}
            else if(mat.shader!=shader)mat.shader=shader;
            mat.SetTexture("_MapaSenda",Textura("Huella del camino"));
            mat.SetTexture("_Grava",Textura("Grava y losas de la senda"));
            mat.SetTexture("_GrassMap",hierbas);mat.SetTexture("_StoneMap",vetas);
            mat.SetColor("_GrassTint",CumbresColor("c5b890"));
            mat.SetColor("_StoneTint",CumbresColor("a19faa"));
            mat.SetColor("_ShadeColor",CumbresColor("a29aa5"));
            mat.SetFloat("_GrassScale",.49f);mat.SetFloat("_StoneScale",.39f);
            EditorUtility.SetDirty(mat);
            return mat;
        }

        static void CuLaderas(Transform raiz,CumbresPlano plano)
        {
            Material material=CuMaterialDeLadera();
            const int partesX=7,partesZ=9,n=24;
            const float paso=.71f;
            Vector3[,] mundo=new Vector3[partesX*n+1,partesZ*n+1];
            for(int i=0;i<mundo.GetLength(0);i++)
            for(int j=0;j<mundo.GetLength(1);j++)
            {
                float x=-44f+i*paso+.16f*(CuRuido(i*.76f,j*.99f,41)-.5f);
                float z=-35f+j*paso+.16f*(CuRuido(i*.91f,j*1.48f,24)-.5f);
                var p=new Vector3(x,0,z);p.y=CuSueloNatural(p,plano);mundo[i,j]=p;
            }
            CuBasamentoDeTerrazas(raiz,plano,mundo,material);
            // Todas las piezas comparten la misma derivada en los bordes. Se usan las posiciones
            // reales desplazadas de la cuadrícula; no se altera ninguna cota ni diagonal de la ladera.
            var normales=new Vector3[partesX*n+1,partesZ*n+1];
            for(int i=0;i<mundo.GetLength(0);i++)
            for(int j=0;j<mundo.GetLength(1);j++)
            {
                Vector3 x=mundo[Mathf.Min(i+1,partesX*n),j]-mundo[Mathf.Max(0,i-1),j];
                Vector3 z=mundo[i,Mathf.Min(j+1,partesZ*n)]-mundo[i,Mathf.Max(0,j-1)];
                normales[i,j]=Vector3.Cross(z,x).normalized;
            }
            for(int row=0;row<partesZ;row++)
            for(int col=0;col<partesX;col++)
            {
                var g=new CuSuperficie(material);
                var normalesLocales=new List<Vector3>((n+1)*(n+1));
                for(int i=0;i<=n;i++)
                for(int j=0;j<=n;j++)
                {
                    int x=col*n+i,z=row*n+j;
                    g.Vertice(mundo[x,z]);normalesLocales.Add(normales[x,z]);
                }
                for(int i=0;i<n;i++)
                for(int j=0;j<n;j++)
                {
                    int a=i*(n+1)+j,b=a+1,d=a+n+1,c=d+1;
                    g.Cara(a,b,c);g.Cara(a,c,d);
                }
                g.Guarda(raiz,"Cumbres_Risco_Ladera_"+col.ToString("00")+"_"+row.ToString("00"),normalesLocales);
            }
        }

        static void CuBasamentoDeTerrazas(Transform raiz,CumbresPlano plano,Vector3[,] relieve,Material material)
        {
            // Las faldas ya se hunden en el terreno. Se cierra el estrato bajo los patios y sus flancos
            // para que una vista rasante desde la quebrada tampoco atraviese el reverso de las laderas.
            const float franja=8f;
            int nx=relieve.GetLength(0)-1,nz=relieve.GetLength(1)-1;
            var celdas=new bool[nx,nz];
            var roca=new CuSuperficie(material);
            var techo=new Dictionary<Vector2Int,int>();
            var baseRoca=new Dictionary<Vector2Int,int>();
            Vector3 Punto(int i,int j,bool inferior)
            {
                var p=relieve[i,j];
                // Misma diagonal, planta y cotas de la superficie que hay encima; todo el volumen
                // nace por debajo del fondo real, incluido el río allí donde cruza estas terrazas.
                p.y-=inferior ? 4.8f+1.4f*CuRuido(p.x*.13f,p.z*.12f,9) : .16f;
                return p;
            }
            int Vertice(int i,int j,bool inferior)
            {
                var tabla=inferior?baseRoca:techo;
                var clave=new Vector2Int(i,j);
                if(tabla.TryGetValue(clave,out int indice))return indice;
                indice=roca.Vertice(Punto(i,j,inferior));tabla.Add(clave,indice);
                return indice;
            }
            bool EstaEnRespaldo(Vector3 p)
            {
                foreach(var t in plano.terrazas)
                {
                    if(CuEnPatio(p,t.puntos))return true;
                    for(int k=0;k<t.puntos.Length;k++)
                        if(CuEje(p,t.puntos[k].mundo,t.puntos[(k+1)%t.puntos.Length].mundo,out _)<=franja)
                            return true;
                }
                return false;
            }
            bool Existe(int i,int j)=>i>=0&&i<nx&&j>=0&&j<nz&&celdas[i,j];
            void Canto(int x,int z,int xx,int zz)
            {
                Vector3 a=Punto(x,z,false),b=Punto(xx,zz,false),c=Punto(xx,zz,true),d=Punto(x,z,true);
                roca.Tri(a,b,c);roca.Tri(a,c,d);
                // Los vértices interiores mantienen su propia normal en la cara de corte.
                roca.Tri(a,c,b);roca.Tri(a,d,c);
            }
            for(int i=0;i<nx;i++)
            for(int j=0;j<nz;j++)
                celdas[i,j]=EstaEnRespaldo((relieve[i,j]+relieve[i+1,j+1])*.5f);
            for(int i=0;i<nx;i++)
            for(int j=0;j<nz;j++)
            {
                if(!celdas[i,j])continue;
                for(int nivel=0;nivel<2;nivel++)
                {
                    bool fondo=nivel==1;
                    int a=Vertice(i,j,fondo),b=Vertice(i,j+1,fondo),c=Vertice(i+1,j+1,fondo),d=Vertice(i+1,j,fondo);
                    roca.Cara(a,c,b);roca.Cara(a,d,c);
                }
                if(!Existe(i-1,j))Canto(i,j,i,j+1);
                if(!Existe(i,j+1))Canto(i,j+1,i+1,j+1);
                if(!Existe(i+1,j))Canto(i+1,j+1,i+1,j);
                if(!Existe(i,j-1))Canto(i+1,j,i,j);
            }
            roca.Guarda(raiz,"Cumbres_Risco_Basamento_De_Terrazas");
        }

        static void CumbresEntorno(Transform mundo,CumbresPlano plano)
        {
            var sierra=Group("Sierras y laderas",mundo);
            CuMontesNevados(sierra);
            CuLaderas(sierra,plano);
            CuRioDeDeshielo(Group("Río de las cinco caídas",mundo),plano);
        }
    }
}
