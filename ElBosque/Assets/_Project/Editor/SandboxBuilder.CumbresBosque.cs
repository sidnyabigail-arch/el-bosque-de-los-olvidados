using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Los polígonos delimitan manchas visibles en la pintura. Cada apoyo se obtiene de un rayo a la
        // ladera real; todos los árboles y peñascos resultantes son modelos cerrados en su propio objeto.
        static void CuVegetacionDeCornisa(Transform raiz,CumbresPlano plano,Dictionary<string,CuModelo> modelos)
        {
            var bosque=Group("Pinar y floración de altura",raiz);
            var rocas=Group("Estratos aflorantes del desfiladero",raiz);
            var laderas=raiz.parent.GetComponentsInChildren<MeshFilter>().Where(f=>f.name.StartsWith("Cumbres_Risco_Ladera_")).ToArray();
            var superficies=new List<MeshCollider>();
            foreach(var f in laderas) {
                var apoyo=f.gameObject.AddComponent<MeshCollider>();apoyo.sharedMesh=f.sharedMesh;superficies.Add(apoyo);
            }
            Physics.SyncTransforms();
            var arboles=raiz.GetComponentsInChildren<CapsuleCollider>().Select(c=>c.transform.position).ToList();
            var piedras=new List<Vector3>();
            var rnd=new System.Random(7219);
            float Valor(float a,float b)=>(float)(a+(b-a)*rnd.NextDouble());
            bool EnCamino(Vector3 p,float margen)
            {
                foreach(var t in plano.terrazas) if(CuEnPatio(p,t.puntos) && p.y>t.cota-2.5f) return true;
                foreach(var r in plano.rutas)
                    for(int i=1;i<r.puntos.Length;i++) {
                        var a=r.puntos[i-1].mundo;var b=r.puntos[i].mundo;
                        if(CuEje(p,a,b,out float t)<r.ancho*.5f+margen && p.y>Mathf.Lerp(a.y,b.y,t)-2.8f) return true;
                    }
                return false;
            }
            bool Dentro(Vector2 p,Vector2[] vs)
            {
                bool dentro=false;
                for(int i=0,j=vs.Length-1;i<vs.Length;j=i++) {
                    var a=vs[i];var b=vs[j];
                    if((a.y>p.y)!=(b.y>p.y) && p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x) dentro=!dentro;
                }
                return dentro;
            }
            bool Suelo(float px,float py,out Vector3 pos)
            {
                var c=plano.camara; var ray=new Ray(c.posicion,new Vector3((px-c.ancho*.5f)/c.f,(c.horizonte-py)/c.f,1).normalized);
                pos=Vector3.zero;float limite=235;bool hay=false;
                foreach(var col in superficies) {
                    if(!col.bounds.IntersectRay(ray) || !col.Raycast(ray,out var golpe,limite)) continue;
                    limite=golpe.distance; pos=golpe.point; hay=true;
                }
                return hay;
            }
            try {
                // Antes de poblar los claros, asentar las coníferas inventariadas en la cara superior
                // que ocupa su mismo píxel. Las de terrazas ya descansan sobre su losa medida.
                foreach(var s in plano.colocaciones.Where(s=>s.pieza.StartsWith("Pino_") || s.pieza=="Arbol_Dorado")) {
                    if(plano.terrazas.Any(t=>CuEnPatio(s.mundo,t.puntos)&&Mathf.Abs(s.mundo.y-t.cota)<.15f)) continue;
                    bool medido=Suelo(s.pintura.x,s.pintura.y,out var pie);
                    if(!medido || EnCamino(pie,.36f)) pie=new Vector3(s.mundo.x,CuSueloNatural(s.mundo,plano),s.mundo.z);
                    var arbol=raiz.Find(s.sector+"/"+s.id);
                    if(arbol) {arboles.Remove(arbol.position); arbol.position=pie-Vector3.up*.055f;arboles.Add(arbol.position);}
                }
                int sec=0;
                void Mancha(string especie,int n,float separacion,float libre,params int[] coords)
                {
                    var pol=new Vector2[coords.Length/2];
                    for(int i=0;i<pol.Length;i++) pol[i]=new Vector2(coords[i*2],coords[i*2+1]);
                    float iz=pol.Min(p=>p.x),de=pol.Max(p=>p.x),arr=pol.Min(p=>p.y),ab=pol.Max(p=>p.y);
                    bool grande=especie.StartsWith("Pino")||especie=="Arbol_Dorado";
                    bool mineral=especie=="Aguja_De_Esquisto"||especie=="Laja_De_Cornisa"||especie=="Cornisa_De_Granito"||especie=="Bloque_Rodado";
                    for(int i=0,logradas=0;i<n*14&&logradas<n;i++) {
                        var pixel=new Vector2(Valor(iz,de),Valor(arr,ab));
                        if(!Dentro(pixel,pol)||!Suelo(pixel.x,pixel.y,out var p)||EnCamino(p,libre)) continue;
                        bool agua=false;
                        for(int m=1;m<plano.cauce.Length;m++) {
                            var a=plano.cauce[m-1];var b=plano.cauce[m];
                            if(CuEje(p,a.mundo,b.mundo,out float t)<.35f+Mathf.Lerp(a.ancho,b.ancho,t)*.48f && p.y<Mathf.Lerp(a.mundo.y,b.mundo.y,t)+.4f) {agua=true;break;}
                        }
                        if(agua) continue;
                        var vecinos=grande?arboles:piedras;
                        if((mineral||grande) && vecinos.Any(q=>CumbresHorizontal(q-p).sqrMagnitude<separacion*separacion)) continue;
                        if(mineral||grande) vecinos.Add(p);
                        p.y-=mineral?(especie=="Aguja_De_Esquisto"?.93f:especie=="Cornisa_De_Granito"?.72f:especie=="Bloque_Rodado"?.24f:.37f):.035f;
                        string nombre=especie+" "+(++sec).ToString("000");
                        var go=modelos[especie].Colocar(mineral?rocas:bosque,nombre,p,Valor(0,360));
                        if(grande) CuColision(go,especie);
                        logradas++;
                    }
                }
                Mancha("Pino_De_Risco",23,3.1f,1.35f,-55,45,375,10,358,174,239,286,139,460,-40,375);
                Mancha("Pino_De_Cauce",19,2.5f,1f,-30,320,267,293,298,466,375,529,228,634,76,572,-30,639);
                Mancha("Pino_De_Risco",15,3.0f,1.3f,-50,479,282,600,223,777,152,905,8,965,-55,825);
                Mancha("Pino_De_Cauce",16,2.25f,1.2f,-60,733,262,746,329,920,196,1035,-30,1060);
                Mancha("Pino_De_Risco",14,2.9f,1.2f,450,8,849,-20,902,88,729,103,602,58,494,140);
                Mancha("Pino_De_Cauce",15,2.45f,1.3f,856,28,1124,39,1123,247,1047,323,948,271);
                Mancha("Pino_De_Risco",14,3f,1.2f,1371,57,1596,57,1597,393,1488,405,1432,249);
                Mancha("Pino_De_Cauce",17,2.45f,1.22f,1406,501,1631,436,1627,1040,1278,1063,1378,900,1518,799);
                Mancha("Pino_De_Cauce",8,2.35f,1.2f,583,967,777,869,1127,860,1089,1060,544,1080);
                Mancha("Arbol_Dorado",10,1.65f,.85f,4,859,476,778,412,979,99,1050,-26,1019);
                Mancha("Arbol_Dorado",9,1.55f,.8f,1045,825,1505,665,1524,827,1243,1006,1091,954);
                Mancha("Arbol_Dorado",5,1.4f,.85f,416,341,751,299,790,453,466,484);
                int[][] cortes={
                    new[]{85,760,321,517,458,498,419,704,309,850,130,862},
                    new[]{381,909,481,767,685,701,853,779,767,897,652,955},
                    new[]{713,723,816,501,1034,519,1100,609,945,784,827,851},
                    new[]{852,552,1034,369,1167,325,1290,421,1113,609,1047,697},
                    new[]{484,392,569,141,764,62,841,30,912,122,791,324,667,439},
                    new[]{683,472,756,339,867,307,954,347,903,492,833,521},
                    new[]{1007,401,1200,320,1455,320,1530,437,1347,530,1175,490},
                    new[]{1107,762,1235,589,1433,542,1526,587,1458,729,1245,817},
                    new[]{-17,1040,110,921,339,921,429,1049},
                    new[]{564,1075,693,937,967,914,1092,1067}
                };
                foreach(var corte in cortes){
                    Mancha("Cornisa_De_Granito",6,2.42f,1.0f,corte);
                    Mancha("Bloque_Rodado",6,.85f,.55f,corte);
                    Mancha("Cesped_De_Altura",17,.25f,.22f,corte);
                    Mancha("Aulaga_Florida",4,.65f,.65f,corte);
                    Mancha("Aguja_De_Esquisto",8,1.6f,.65f,corte);
                    Mancha("Laja_De_Cornisa",17,1.1f,.58f,corte);
                    Mancha("Cojin_De_Flores",22,.2f,.18f,corte);
                    Mancha("Flores_De_Campanilla",13,.2f,.19f,corte);
                }
                // Matitas escalonadas sobre la cara de la misma piedra que las sujeta.
                // El borde exterior de la terraza determina el giro real del faldón.
                int cortina=0;
                foreach(var patio in plano.terrazas) {
                    for(int i=0;i<patio.puntos.Length;i++) {
                        var a=patio.puntos[i].mundo;var b=patio.puntos[(i+1)%patio.puntos.Length].mundo;
                        var labio=b-a;var exterior=CumbresDerecha(labio);var medio=(a+b)*.5f;
                        if(CuEnPatio(medio+exterior*.12f,patio.puntos)) exterior=-exterior;
                        int n=Mathf.FloorToInt(labio.magnitude/1.86f);
                        for(int j=0;j<n;j++) {
                            var p=Vector3.Lerp(a,b,(j+.40f)/n)+exterior*.015f;
                            bool paso=plano.rutas.Any(r=>r.puntos.Skip(1).Select((t,k)=>CuEje(p,t.mundo,r.puntos[k].mundo,out _)).Min()<r.ancho*.5f+.36f);
                            if(paso||Valor(0,1)>.64f) continue;
                            float giro=Quaternion.LookRotation(-exterior,Vector3.up).eulerAngles.y;
                            modelos["Cortina_De_Liquen"].Colocar(bosque,"Liquen del muro "+(++cortina),p+Vector3.up*.018f,giro);
                        }
                    }
                }
            }
            finally {foreach(var col in superficies) UnityEngine.Object.DestroyImmediate(col);}
        }
    }
}
