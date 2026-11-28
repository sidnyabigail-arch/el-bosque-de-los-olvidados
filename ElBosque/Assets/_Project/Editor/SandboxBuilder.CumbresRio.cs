using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static float CuCabeceraDelManantial(Vector3 mundo, CumbresPlano plano, float altura)
        {
            var nacimiento=plano.cauce[0];
            float avance=mundo.z-nacimiento.mundo.z;
            if(avance<=0 || avance>=10.2f) return altura;
            float eje=nacimiento.mundo.x-.06f*avance;
            float distancia=Mathf.Abs(mundo.x-eje);
            float fondo=nacimiento.mundo.y+.01375f*avance-.38f;
            float humedal=Mathf.Max(0,distancia-.69f)*1.65f;
            float mezcla=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(7.5f,10.2f,avance));
            return Mathf.Lerp(altura,Mathf.Min(altura,fondo+humedal),mezcla);
        }

        static Material CuAguaDeDeshielo()
        {
            const string ruta = CumbresMateriales + "/Río de la campanera.mat";
            var shader = Shader.Find("ElBosque/Cumbres/Río de deshielo");
            const string rutaPincel=CuDirectorioTexturas+"Pinceladas del deshielo.png";
            var importador=(TextureImporter)AssetImporter.GetAtPath(rutaPincel);
            if(importador && (importador.sRGBTexture || importador.filterMode!=FilterMode.Trilinear))
            {
                importador.sRGBTexture=false;importador.filterMode=FilterMode.Trilinear;
                importador.wrapMode=TextureWrapMode.Repeat;importador.mipmapEnabled=true;importador.SaveAndReimport();
            }
            var pincel = AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas + "Pinceladas del deshielo.png");
            if (!shader || !pincel)
                throw new InvalidOperationException("Falta el shader o la textura de las cinco caídas de Cumbres.");
            var agua = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (!agua)
            {
                agua = new Material(shader);
                AssetDatabase.CreateAsset(agua, ruta);
            }
            else if (agua.shader != shader) agua.shader = shader;
            agua.SetTexture("_Brushes", pincel);
            // Pozas, cortina en sombra, reflejos del cielo y espuma medidos en la pintura v3.
            agua.SetColor("_Deep", CumbresColor("34566a"));
            agua.SetColor("_Pool", CumbresColor("518f9e"));
            agua.SetColor("_Glint", CumbresColor("a2cbd5"));
            agua.SetColor("_Chute", CumbresColor("6b9cbb"));
            agua.SetColor("_White", CumbresColor("e6ebf6"));
            agua.SetFloat("_Current", .24f);
            agua.SetFloat("_Torrent", 1.43f);
            EditorUtility.SetDirty(agua);
            return agua;
        }

        static void CuRioDeDeshielo(Transform raiz, CumbresPlano plano)
        {
            var agua = CuAguaDeDeshielo();
            var mojada = CumbresMat("Esquisto húmedo de la garganta", "74818a",
                CuDirectorioTexturas + "Vetas del risco.png", .53f);
            mojada.SetFloat("_LightWrap", .78f);
            mojada.SetFloat("_ShadeSoftness", .33f);
            mojada.SetColor("_ShadeColor", CumbresColor("a0aec0"));
            EditorUtility.SetDirty(mojada);
            var ladera = CuMaterialDeLadera();

            var estaciones = new List<CumbresAgua>(plano.cauce);
            var nacimiento = estaciones[0];
            var fin = estaciones[estaciones.Count - 1];
            // El barranco continúa delante del encuadre y bajo el camino de llegada.
            estaciones.Insert(0, new CumbresAgua {
                mundo = nacimiento.mundo + new Vector3(-.48f,.11f,8), ancho = 1.28f, tipo = "agua"
            });
            foreach (float avance in new[] {4f, 12f, 24f, 44f})
                estaciones.Add(new CumbresAgua {
                    mundo = fin.mundo + new Vector3(.047f*avance, -.024f*avance, -avance),
                    ancho = 1.63f + .22f*Mathf.Sin(avance*.23f), tipo = "agua"
                });
            for (int i=0; i<estaciones.Count; i++)
            {
                var dato = estaciones[i];
                Vector3 eje = CumbresHorizontal(estaciones[Math.Min(i+1, estaciones.Count-1)].mundo -
                                                estaciones[Math.Max(i-1, 0)].mundo).normalized;
                float desplazamiento = dato.tipo=="labio" ? -.17f : dato.tipo=="caida" ? .40f : 0;
                // Las dos cotas del plano comparten fila en planta. El salto real tiene un vuelo
                // limitado de 57 cm entre el labio y la recepción, conservando sus cinco desniveles.
                estaciones[i] = new CumbresAgua {
                    mundo = dato.mundo + eje*desplazamiento, ancho = dato.ancho, tipo = dato.tipo
                };
            }
            Vector3 Direccion(int i)
            {
                int siguiente = Mathf.Min(i+1, estaciones.Count-1), anterior = Mathf.Max(0,i-1);
                return CumbresHorizontal(estaciones[siguiente].mundo - estaciones[anterior].mundo).normalized;
            }

            Vector3 puntoAnterior = estaciones[0].mundo;
            float metros = 0, desdeGolpe = 50;
            const int columnas = 18;
            for (int seg=0; seg<estaciones.Count-1; seg++)
            {
                var a = estaciones[seg];
                var b = estaciones[seg+1];
                bool salto = b.tipo=="caida";
                float largo = Vector3.Distance(a.mundo,b.mundo);
                int filas = Mathf.Max(4, Mathf.CeilToInt(largo/.24f));
                var aguaTramo = new CuSuperficie(agua);
                var cauce = new CuSuperficie(mojada,ladera);
                var direccionA = Direccion(seg);
                var direccionB = Direccion(seg+1);
                var curso = CumbresHorizontal(b.mundo - a.mundo).normalized;
                float horizontal = CumbresHorizontal(b.mundo-a.mundo).magnitude;
                // Secciones del lecho, los hombros mojados y la roca que emerge en las dos orillas.
                float[] margen = {-2.2f,-1.22f,-.71f,-.36f,-.14f,0, .14f,.36f,.71f,1.22f,2.2f};
                int perfiles = margen.Length+3;

                for (int j=0; j<=filas; j++)
                {
                    float t = j/(float)filas, k = 1-t;
                    Vector3 centro;
                    Vector3 eje;
                    if (salto)
                    {
                        var p1 = a.mundo+curso*horizontal*.69f;
                        var p2 = b.mundo-curso*.028f+Vector3.up*(a.mundo.y-b.mundo.y)*.45f;
                        centro = k*k*k*a.mundo+3*k*k*t*p1+3*k*t*t*p2+t*t*t*b.mundo;
                        eje = Vector3.Slerp(direccionA,direccionB,t);
                    }
                    else
                    {
                        var inicio = direccionA*horizontal;
                        var final = direccionB*horizontal;
                        var xy = (2*t*t*t-3*t*t+1)*a.mundo+(t*t*t-2*t*t+t)*inicio
                                +(-2*t*t*t+3*t*t)*b.mundo+(t*t*t-t*t)*final;
                        centro = new Vector3(xy.x, Mathf.Lerp(a.mundo.y,b.mundo.y,t), xy.z);
                        eje = CumbresHorizontal((6*t*t-6*t)*a.mundo+(3*t*t-4*t+1)*inicio
                              +(6*t-6*t*t)*b.mundo+(3*t*t-2*t)*final).normalized;
                    }
                    var lateral = new Vector3(-eje.z,0,eje.x).normalized;
                    float paso = Vector3.Distance(centro,puntoAnterior);
                    metros += paso; desdeGolpe += paso;
                    if (salto && j==filas) desdeGolpe=0;
                    puntoAnterior = centro;

                    float ancho = Mathf.Lerp(a.ancho,b.ancho, t*t*(3-2*t));
                    float vuelo = salto ? Mathf.Sin(t*Mathf.PI) : 0;
                    float cortina = salto ? Mathf.SmoothStep(0,1,Mathf.Clamp01(t*5)) : 0;
                    float labio = salto ? 1-Mathf.SmoothStep(0,1,Mathf.Clamp01(t*8)) :
                        b.tipo=="labio" ? Mathf.SmoothStep(0,1,Mathf.Clamp01(1-(1-t)*largo/.18f)) : 0;
                    float medio = ancho*.5f + .055f;
                    float Acera(float f)
                    {
                        float lado = f<0 ? 3.0f : 10.5f;
                        return medio*(1+.052f*Mathf.Sin(metros*2.1f+lado)+.026f*Mathf.Cos(metros*4.11f+lado));
                    }
                    Vector3 Superficie(float f)
                    {
                        var p = centro+lateral*(f*Acera(f));
                        // Surcos desiguales y bordes lobulados: la caída tiene sección y un labio curvo.
                        p+=eje*vuelo*(.034f+.043f*Mathf.Cos(11.4f*f+seg)+.026f*Mathf.Cos(22*f+1.7f));
                        p.y+=.017f*(1-f*f)+vuelo*.013f*Mathf.Sin(f*18+seg);
                        return p;
                    }
                    for (int columna=0; columna<=columnas; columna++)
                    {
                        float f=2*columna/(float)columnas-1;
                        aguaTramo.Vertice(Superficie(f),new Vector2(metros,f*.5f),
                            new Vector4(2*Acera(f),salto?Mathf.Max(0,(1-t)*largo):desdeGolpe,cortina,labio));
                    }

                    float Perfil(float distancia, int lado)
                    {
                        // Más alto junto a la orilla, vuelve a penetrar en la ladera exterior.
                        float rugoso=.84f+.16f*Mathf.Sin(metros*2f+.6f*lado)+.21f*Mathf.Sin(metros*.82f+lado);
                        if (distancia<=.14f) return Mathf.Lerp(-.012f,.10f,distancia/.14f);
                        if (distancia<=.71f) return (.10f+(distancia-.14f)*.73f)*rugoso;
                        return (.516f+(distancia-.71f)*.51f)*rugoso;
                    }
                    void Borde(float distancia, int lado)
                    {
                        var p=Superficie(lado)+lateral*(distancia*lado);
                        p.y+=Perfil(distancia,lado);
                        if (distancia>1.22f)
                            p.y=Mathf.Min(CuSueloNatural(p,plano)-.19f,p.y);
                        // Bajo el labio el esquisto queda detrás de las hebras que caen.
                        p-=eje*(vuelo*.19f);
                        cauce.Vertice(p);
                    }

                    for (int q=0; q<6; q++) Borde(-margen[q],-1);
                    foreach (float f in new[]{-.52f,0,.52f})
                    {
                        var p=Superficie(f)-Vector3.up*(.11f+.09f*(1-Mathf.Abs(f)));
                        p-=eje*(vuelo*.23f);
                        cauce.Vertice(p);
                    }
                    Borde(0,1);
                    for (int q=6; q<margen.Length; q++) Borde(margen[q],1);

                    if (j==0) continue;
                    void Une(CuSuperficie superficie,int n, bool orilla)
                    {
                        int anterior=(j-1)*n, actual=j*n;
                        for (int x=0; x<n-1; x++)
                        {
                            int mat=(orilla && (x<2 || x>=n-3))?1:0;
                            superficie.Cara(anterior+x,anterior+x+1,actual+x,mat);
                            superficie.Cara(anterior+x+1,actual+x+1,actual+x,mat);
                        }
                    }
                    Une(aguaTramo,columnas+1,false);
                    Une(cauce,perfiles+1,true);
                }
                string clave = seg.ToString("D2");
                aguaTramo.Guarda(raiz, (salto?"Cumbres_Cascada_":"Cumbres_Cauce_")+clave);
                cauce.Guarda(raiz,"Cumbres_Risco_Lecho_"+clave);
            }
        }
    }
}
