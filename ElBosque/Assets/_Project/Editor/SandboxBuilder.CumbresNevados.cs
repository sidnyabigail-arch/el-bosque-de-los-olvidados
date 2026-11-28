using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void CuMontesNevados(Transform raiz)
        {
            var shader=Shader.Find("ElBosque/Cumbres/Nevado");
            if(!shader) throw new InvalidOperationException("Falta el shader del macizo nevado de Cumbres.");
            const string archivo="Assets/_Project/Materials/Cumbres/Estratos de alta montaña.mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(archivo);
            if(!mat) {mat=new Material(shader);AssetDatabase.CreateAsset(mat,archivo);}
            else mat.shader=shader;
            mat.SetColor("_RocaUmbria",CumbresColor("3c425a"));mat.SetColor("_RocaSol",CumbresColor("958a95"));
            mat.SetColor("_NieveUmbria",CumbresColor("8998bd"));mat.SetColor("_NieveSol",CumbresColor("e3e1eb"));
            EditorUtility.SetDirty(mat);

            // Delante hay espolones oscuros y más atrás dos circos glaciares. Son crestas continuas:
            // las dos laderas de cada divisoria pertenecen al mismo macizo y comparten sus vértices.
            float Ruido(float x,float z,int semilla) => Mathf.PerlinNoise(x+semilla*1.419f,z+semilla*.813f);
            // Perfil frontal en puntos de la pintura. Los macizos posteriores ocupan las
            // hendiduras del primero, de modo que la imagen muestre varias aristas y planos.
            float[] pixX={-1200,-720,-355,-190,-53,38,114,201,284,385,427,530,614,699,788,864,917,1019,1094,1167,1217,1296,1390,1468,1570,1705,1880,2060,2310,2850};
            float[] pixY={14,91,-14,114,29,127,56,108,4,54,102,27,113,19,133,63,102,17,95,39,108,72,14,99,39,115,-8,86,-8,92};
            float Perfil(float px)
            {
                int j=Array.BinarySearch(pixX,px);
                if(j>=0)return pixY[j];
                j=Mathf.Clamp(~j,1,pixX.Length-1);
                return Mathf.Lerp(pixY[j-1],pixY[j],Mathf.InverseLerp(pixX[j-1],pixX[j],px));
            }
            float granito(float x,int banda) => 2.1f*Ruido(x*.21f,.48f,banda+2);
            Vector3 Muestra(float x,float t,int cordal,out float nieve)
            {
                float f=Mathf.Abs(t);
                float contrafuerte=Ruido(x*.081f,cordal*5f+f*.49f,19);
                float desplazamiento=6.9f*Mathf.Sin(x*.069f+cordal*1.7f)+2.9f*Mathf.Sin(x*.181f+cordal)+
                                      (Ruido(x*.24f,1.3f,21+cordal)-.5f)*2.3f;
                float ancho=(t<0?21:14)+(cordal==0?3f:1f)+contrafuerte*6.3f;
                float z=77f+cordal*18f+desplazamiento+t*ancho;
                float divisoria=77f+cordal*18f+desplazamiento;
                float px=768f+(x-6.592819f)*3000f/(divisoria+88.692637f);
                float py=Perfil(px+cordal*91f)-cordal*91f+(Ruido(x*.41f,2,19+cordal)-.5f)*12.5f;
                float cresta=35.631f-(py+480f)*(divisoria+88.692637f)/3000f;
                float quiebro=x*.244f+.63f*Mathf.Sin(.17f*x)+cordal*2.33f+
                               t*(1.15f+1.15f*Mathf.Sin(.125f*x+cordal))+Ruido(x*.20f,z*.17f,13)*.64f;
                // Las espinas acanaladas y los pequeños hombros crean salientes definidos en perfil.
                float filo=1-Mathf.Abs(Mathf.Sin(quiebro));
                float franja=Mathf.Sin(Mathf.PI*f);
                float facetado=Mathf.Pow(filo,1.64f);
                float repliegue=(facetado*5.1f-1.60f)*franja;
                z+=(facetado*5.15f-1.39f)*franja*(t<0?-1:1);
                x+=1.29f*Mathf.Sin(quiebro+.31f*f)*franja;
                float pie=-7.6f+cordal*1.55f;
                float finura=.043f*Mathf.Sin((f*2.65f+.28f*Mathf.Sin(x*.16f+cordal))*Mathf.PI*2f)*Mathf.Sin(Mathf.PI*f);
                float y=Mathf.Lerp(cresta,pie,Mathf.Pow(f,.90f)+finura)+repliegue;
                y+=(Ruido(x*.49f,z*.36f,35)-.5f)*1.73f*franja;
                // Pequeñas agujas dentro de cada espolón, con quiebros oblicuos entre sus bancales.
                y+=.62f*(1-Mathf.Abs(Mathf.Sin(x*.84f+z*.57f+granito(x,cordal))))*franja;
                nieve=1-f+((1-filo)*.19f-.10f)+.05f*Ruido(x*.24f,z*.27f,2);
                return new Vector3(x,y,z);
            }
            for(int cordal=0;cordal<3;cordal++)
            {
                const int segmentos=7, ancho=50, largo=52;
                const float paso=.5396f;
                for(int parte=0;parte<segmentos;parte++)
                {
                    var s=new CuSuperficie(mat);var normales=new List<Vector3>();
                    for(int i=0;i<=ancho;i++)
                    for(int j=0;j<=largo;j++)
                    {
                        float x=-89+(parte*ancho+i)*paso;
                        float t=-1f+2f*j/largo;
                        var p=Muestra(x,t,cordal,out float nieve);
                        var tx=Muestra(x+.19f,t,cordal,out _)-Muestra(x-.19f,t,cordal,out _);
                        var tz=Muestra(x,t+.010f,cordal,out _)-Muestra(x,t-.010f,cordal,out _);
                        var normal=Vector3.Cross(tz,tx).normalized;
                        s.Vertice(p,default,new Vector4(nieve,cordal*.5f,0,0));normales.Add(normal);
                    }
                    for(int i=0;i<ancho;i++)
                    for(int j=0;j<largo;j++)
                    {
                        int a=i*(largo+1)+j,b=a+1,c=b+largo+1,d=a+largo+1;
                        s.Cara(a,b,d);s.Cara(b,c,d);
                    }
                    s.Guarda(raiz,"Cumbres_Fondo_Cresta_"+(cordal*segmentos+parte+1).ToString("D2"),normales);
                }
            }
        }
    }
}
