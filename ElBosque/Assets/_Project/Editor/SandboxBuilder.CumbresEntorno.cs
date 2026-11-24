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
            foreach(var ruta in plano.rutas) {
                if(ruta.id!="r14"&&ruta.id!="r01") continue;
                for(int i=1;i<ruta.puntos.Length;i++) {
                    var a=ruta.puntos[i-1].mundo;var b=ruta.puntos[i].mundo;
                    float borde=CuEje(p,a,b,out float t)-ruta.ancho*.5f;
                    if(borde>4.8f) continue;
                    float corona=Mathf.Lerp(a.y,b.y,t)-.075f;
                    float vertiente=Mathf.Max(0,borde)*(.53f+.14f*CuRuido(p.x*.27f,p.z*.27f,7));
                    if(distancia>ancho+.30f) altura=Mathf.Max(altura,corona-vertiente);
                }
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
            return altura;
        }

        static void CuMontes(Transform raiz)
        {
            var materiales=new[]{
                CumbresMat("Roca azul lejana","73809b"), CumbresMat("Granito a contraluz","626578"),
                CumbresMat("Lajas a la luz","9a969b"), CumbresMat("Nieve a la sombra","aeb9d2"),
                CumbresMat("Nieve en la cresta","e0dce1"), CumbresMat("Nieve al sol","f5e9dd") };
            // Los ventisqueros lejanos reciben las mismas pinceladas de la sierra,
            // con un contraste menor donde interviene la distancia atmosférica.
            var veta=AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas+"Vetas del risco.png");
            var nievePintada=AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas+"Cal batida al sol.png");
            for(int m=0;m<materiales.Length;m++) {
                var tinta=materiales[m];
                tinta.SetTexture("_BaseMap",m<3?veta:nievePintada);
                tinta.SetFloat("_MapScale",.34f);
                tinta.SetFloat("_LightWrap",.74f);
                tinta.SetFloat("_ShadeSoftness",.17f);
                tinta.SetColor("_ShadeColor",CumbresColor("bbc3d4"));
                EditorUtility.SetDirty(tinta);
            }
            float[] u={-120,35,152,251,380,484,602,735,890,1020,1150,1290,1404,1510,1665};
            float[] v={-79,-39,18,-32,46,-61,13,-89,-40,37,-77,-32,39,-36,-20};
            for(int k=0;k<u.Length;k++)
            {
                var rng=new System.Random(k+328);
                float z=94+((k*7)%4)*7;
                float dz=z+88.692637f;
                var cima=new Vector3(6.592819f+(u[k]-768f)*dz/3000f,35.631f-(v[k]+480f)*dz/3000f,z);
                float alto=13+(float)rng.NextDouble()*8;
                float ancho=14+(float)rng.NextDouble()*13;
                var s=new CuSuperficie(materiales);
                const int sectores=46, niveles=15;
                var puntos=new Vector3[niveles,sectores];
                float angBase=(float)rng.NextDouble()*6.28f;
                float canal(float a,float t)
                {
                    float sinuoso=a+.26f*Mathf.Sin(a*2.0f+angBase)+.28f*t;
                    return .52f+.27f*Mathf.Sin(sinuoso*5.0f+angBase)+.14f*Mathf.Sin(a*13.0f+2*t)+.07f*Mathf.Cos(a*18.0f-4*t);
                }
                for(int l=0;l<niveles;l++) {
                    float t=.018f+1.045f*Mathf.Pow(l/(niveles-1f),1.23f);
                    for(int i=0;i<sectores;i++) {
                        float a=i*Mathf.PI*2/sectores;
                        float roca=canal(a,t);
                        float plegado=.64f+.45f*roca*roca;
                        float ang=a+.15f*Mathf.Sin(t*3.5f+angBase)+.072f*t*Mathf.Cos(2*a);
                        float radio=Mathf.Pow(t,.77f)*plegado*(1+.085f*Mathf.Sin(a*4+angBase));
                        float muesca=.09f*Mathf.Sin(7*a+angBase+3*t)+.034f*Mathf.Cos(13*a-2*t);
                        puntos[l,i]=cima+new Vector3(Mathf.Cos(ang)*radio*ancho-ancho*.145f*t,
                            -alto*t*(1+muesca*Mathf.Sin(t*Mathf.PI)),Mathf.Sin(ang)*radio*ancho*.84f+ancho*.11f*t);
                    }
                }
                var malla=new int[niveles,sectores];var norm=new List<Vector3>();
                for(int l=0;l<niveles;l++)
                    for(int i=0;i<sectores;i++) {
                        Vector3 tangente=puntos[l,(i+1)%sectores]-puntos[l,(i+sectores-1)%sectores];
                        Vector3 bajada=puntos[Math.Min(l+1,niveles-1),i]-(l>0?puntos[l-1,i]:cima);
                        Vector3 normal=Vector3.Cross(tangente,bajada).normalized;
                        if(normal.y<0)normal=-normal;
                        malla[l,i]=s.Vertice(puntos[l,i]);norm.Add(normal);
                    }
                int remate=s.Vertice(cima);norm.Add(Vector3.up);
                for(int i=0;i<sectores;i++) {
                    int j=(i+1)%sectores;
                    s.Cara(remate,malla[0,j],malla[0,i],5);
                    for(int l=0;l<niveles-1;l++) {
                        float a=(i+.53f)*Mathf.PI*2/sectores;
                        float t=.018f+1.045f*Mathf.Pow((l+.47f)/(niveles-1),1.23f);
                        float garganta=canal(a,t);
                        var n=norm[malla[l,i]];
                        float luz=(n.x*.50f+n.y*.75f-n.z*.20f)*.48f+.48f;
                        float limite=.09f+garganta*.39f+.04f*Mathf.Sin(9*a+12*t+angBase);
                        int roca=luz>.79f?2:luz>.50f?0:1;
                        int nieve=luz>.80f?5:luz>.61f?4:3;
                        s.Cara(malla[l,i],malla[l,j],malla[l+1,i],t<limite?nieve:roca);
                        s.Cara(malla[l,j],malla[l+1,j],malla[l+1,i],t+.025f<limite?nieve:roca);
                    }
                }
                s.Guarda(raiz,"Cumbres_Fondo_Cresta_"+(k+1).ToString("D2"),norm);
            }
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
            var hierbas=Textura("Hierbas de la cornisa");
            var vetas=Textura("Vetas del risco");
            var mat=AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if(!mat){mat=new Material(shader);AssetDatabase.CreateAsset(mat,ruta);}
            else if(mat.shader!=shader)mat.shader=shader;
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
