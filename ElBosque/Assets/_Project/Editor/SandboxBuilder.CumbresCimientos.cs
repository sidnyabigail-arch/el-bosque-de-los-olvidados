using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void CuPigmentoTallado(Material material,string clave)
        {
            bool Incluye(params string[] nombres)=>nombres.Any(q=>clave.IndexOf(q,StringComparison.OrdinalIgnoreCase)>=0);
            if(clave=="CumLaton" || clave=="CumLatonLuz" || clave=="CumLatonOscuro" ||
               clave=="TalBronce" || clave=="TalLaton" || clave=="TalOro")
            {
                var bronce=Shader.Find("ElBosque/Cumbres/Bronce de campana");
                if(!bronce)throw new InvalidOperationException("No se importó el bronce de las Cumbres.");
                var tinta=material.GetColor("_BaseColor");
                material.shader=bronce;
                bool fundida=clave.StartsWith("CumLaton",StringComparison.Ordinal) || clave=="TalBronce";
                material.SetFloat("_Fundicion",fundida?1f:.15f);
                if(clave=="CumLaton")tinta=CumbresColor("e5a137");
                else if(clave=="CumLatonLuz")tinta=CumbresColor("ffe19a");
                else if(clave=="CumLatonOscuro")tinta=CumbresColor("98612e");
                material.SetColor("_BaseColor",tinta);
                EditorUtility.SetDirty(material);
                return;
            }
            string mapa;float frecuencia;
            if(Incluye("Roca","Esquisto","Cuarzo","Granito","Fractura","Fisura","Laja","CornUmbria","CornPizarra","CornPanza","CornCresta","CornTesta","CornCapilar","CornVeta","OrillaMojada","OrillaHumedad"))
            {
                mapa="Esquisto al corte";frecuencia=.63f;
                var roca=Shader.Find("ElBosque/Cumbres/Granito con liquen");
                if(!roca)throw new InvalidOperationException("No se importó el granito de Cumbres.");
                var pigmento=material.GetColor("_BaseColor");
                material.shader=roca;material.SetColor("_BaseColor",pigmento);
                material.SetFloat("_Liquen",Incluye("OrillaMojada","OrillaHumedad")?.23f:.81f);
                // Las facetas contiguas del mismo canto comparten un pigmento base. La luz
                // de la escena modela la arista: no alternar franjas claras y oscuras por cara.
                if(clave.StartsWith("CumCorn",StringComparison.Ordinal))
                    material.SetColor("_BaseColor",CumbresColor(clave=="CumCornCresta"?"a59dab":
                        clave=="CumCornTesta"?"a099a7":clave=="CumCornUmbria"?"8a8697":"928e9e"));
                material.SetColor("_ShadeColor",CumbresColor("a1a6bd"));
                material.SetFloat("_ShadeSoftness",.32f);
                material.SetFloat("_LightWrap",.48f);
                material.SetFloat("_HighlightBoost",.055f);
            }
            else if(Incluye("Teja","Ceramica","PizarraFondo"))
            {
                mapa="Arcilla de cubierta";frecuencia=.85f;
            }
            else if(Incluye("Sillar","Canter","Dovela","Caliza","Enluc","Revoco","Moldura","CumCal","TalCal"))
            {
                mapa="Talla de caliza";frecuencia=.93f;
            }
            else return;
            var tile=AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas+mapa+".png");
            if(!tile)throw new InvalidOperationException("Falta el pigmento regional "+mapa);
            material.SetTexture("_BaseMap",tile);
            material.SetFloat("_MapScale",frecuencia);
            material.SetFloat("_MapObjectSpace",1);
            EditorUtility.SetDirty(material);
        }

        // Construir al final de la colocación. Los pilares se prueban contra el FBX del puente,
        // los descansos y el terreno que el jugador ve. Un carril de prueba no sostiene una pared.
        static void CuAsentarCanteria(Transform arte,CumbresPlano plano)
        {
            Transform region=arte.parent;
            var raices=Group("Cimientos y estratos de apoyo",arte);
            var terreno=CuMaterialDeLadera();
            var piedra=CumbresMat("Fábrica de los cimientos","b8a9aa",CuDirectorioTexturas+"Cantería de junta seca.png",.57f);
            CumbresMat("Sillar del muro de contención","c9b7b6",CuDirectorioTexturas+"Cantería de junta seca.png",.47f);
            var materiales=new[]{piedra,terreno};
            var soportes=new List<MeshCollider>();
            var prestados=new List<MeshCollider>();
            var filtros=region.GetComponentsInChildren<MeshFilter>();
            var muros=filtros.Where(f=>f.sharedMesh &&
                (f.sharedMesh.name=="Pretil_De_Silleria" || f.sharedMesh.name=="Pilar_De_Pretil" ||
                 f.sharedMesh.name=="Pilar_Linterna")).ToArray();
            foreach(var f in filtros)
            {
                if(!f.sharedMesh || !f.TryGetComponent<MeshRenderer>(out var mr) || !mr.enabled)continue;
                string nombre=f.sharedMesh.name;
                bool valido=nombre.StartsWith("Cumbres_Risco_Ladera_",StringComparison.Ordinal) ||
                    nombre.StartsWith("Cumbres_Terraza_",StringComparison.Ordinal) ||
                    nombre.StartsWith("Cumbres_Sendero_",StringComparison.Ordinal) ||
                    nombre.StartsWith("Cumbres_Encuentro_",StringComparison.Ordinal) ||
                    nombre=="Cumbres_Banqueta_Del_Patio_Medio" || nombre=="Puente_Bajo" || nombre=="Puente_Alto" ||
                    nombre=="Laja_De_Cornisa" || nombre=="Cornisa_De_Granito" || nombre.StartsWith("Pared_De",StringComparison.Ordinal);
                if(!valido)continue;
                var col=f.GetComponents<MeshCollider>().FirstOrDefault(c=>c.sharedMesh==f.sharedMesh && !c.convex && c.enabled);
                if(!col)
                {
                    col=f.gameObject.AddComponent<MeshCollider>();col.sharedMesh=f.sharedMesh;prestados.Add(col);
                }
                soportes.Add(col);
            }
            Physics.SyncTransforms();
            float Asiento(Vector3 p)
            {
                var origen=p+Vector3.up*.078f;
                var ray=new Ray(origen,Vector3.down);
                float d=80f;
                foreach(var col in soportes)
                {
                    Bounds bb=col.bounds;
                    if(p.x<bb.min.x || p.x>bb.max.x || p.z<bb.min.z || p.z>bb.max.z ||
                       bb.min.y>origen.y || bb.max.y<origen.y-d)continue;
                    if(col.Raycast(ray,out var hit,d) && hit.normal.y>.12f)d=hit.distance;
                }
                return d<80?origen.y-d:CuSueloNatural(p,plano);
            }
            // Los encuentros que pasan sobre una rampa inferior conservan su gálibo.
            bool HayPasoDebajo(Vector3 p,float bajo)
            {
                foreach(var r in plano.rutas)
                for(int i=1;i<r.puntos.Length;i++)
                {
                    var a=r.puntos[i-1].mundo;var b=r.puntos[i].mundo;
                    if(CuEje(p,a,b,out float t)>r.ancho*.5f+.1f)continue;
                    float y=Mathf.Lerp(a.y,b.y,t);
                    if(y<p.y-.55f && y+1.46f>bajo)return true;
                }
                return false;
            }
            // Forma cerrada, de eje local al muro. El bisel exterior de cada esquina evita
            // dibujar un prisma rectangular contra la ladera; arriba continúa el aparejo del pretil.
            void CarasDeBase(CumbresCaras caras,Vector3[] superior,Vector3[] intermedia,Vector3[] baseRoca)
            {
                Vector3 centro=superior.Aggregate(Vector3.zero,(a,b)=>a+b)/superior.Length;
                for(int i=0;i<superior.Length;i++)
                {
                    int j=(i+1)%superior.Length;
                    var a=superior[i];var b=superior[j];var c=intermedia[j];var d=intermedia[i];
                    bool directa=Vector3.Dot(Vector3.Cross(b-a,c-a),(a+b)*.5f-centro)>0;
                    if(directa){caras.Quad(0,a,b,c,d);caras.Quad(1,d,c,baseRoca[j],baseRoca[i]);}
                    else {caras.Quad(0,b,a,d,c);caras.Quad(1,c,d,baseRoca[i],baseRoca[j]);}
                    if(Vector3.Cross(a-centro,b-centro).y>0)caras.Tri(0,centro,a,b);
                    else caras.Tri(0,centro,b,a);
                }
            }
            var puentes=filtros.Where(f=>f.sharedMesh && (f.sharedMesh.name=="Puente_Bajo" ||
                f.sharedMesh.name=="Puente_Alto")).ToArray();
            // En el borde de un tablero un mismo pilar tiene parte de la planta fuera de la
            // bóveda. Allí la estructura porta hacia dentro, nunca del poste al fondo del río.
            bool BovedaOPatio(Vector3 p,out Vector3 haciaDentro,out float alcance)
            {
                haciaDentro=Vector3.zero;alcance=0;
                foreach(var puente in puentes)
                {
                    var local=puente.transform.InverseTransformPoint(p);var b=puente.sharedMesh.bounds;
                    if(Mathf.Abs(local.y)>.65f || local.x<b.min.x-.70f || local.x>b.max.x+.70f ||
                       local.z<b.min.z-.92f || local.z>b.max.z+.92f)continue;
                    float desdeElCanto=Mathf.Max(local.z-b.max.z,b.min.z-local.z);
                    haciaDentro=puente.transform.forward*(local.z>=b.center.z?-1:1);
                    alcance=Mathf.Clamp(.36f+desdeElCanto,.24f,1.1f);
                    return true;
                }
                float mejor=1.16f;
                foreach(var t in plano.terrazas)
                {
                    if(Mathf.Abs(t.cota-p.y)>.39f)continue;
                    for(int i=0;i<t.puntos.Length;i++)
                    {
                        var a=t.puntos[i].mundo;var b=t.puntos[(i+1)%t.puntos.Length].mundo;
                        float d=CumbresSegmento(p,a,b,out var pie);
                        if(d>=mejor)continue;
                        var dentro=CumbresDerecha(b-a);
                        if(!CuEnPatio((a+b)*.5f+dentro*.065f,t.puntos))dentro=-dentro;
                        mejor=d;haciaDentro=dentro;
                        alcance=Mathf.Clamp(.32f+Vector3.Dot(pie-p,dentro),.19f,1.4f);
                    }
                }
                return haciaDentro.sqrMagnitude>.8f;
            }
            int corregidos=0;
            try
            {
                foreach(var f in muros)
                {
                    var b=f.sharedMesh.bounds;
                    float x0=b.min.x+.028f,x1=b.max.x-.028f,z0=b.min.z+.029f,z1=b.max.z-.029f;
                    float cx=(x0+x1)*.5f,cz=(z0+z1)*.5f,cal=b.min.y+.014f;
                    Vector3 Punto(float x,float z)=>f.transform.TransformPoint(new Vector3(x,cal,z));
                    float bisel=Mathf.Min(.11f,(z1-z0)*.17f);
                    var corona=new[]{Punto(x0+bisel,z0),Punto(cx,z0),Punto(x1-bisel,z0),Punto(x1,z0+bisel),
                        Punto(x1,z1-bisel),Punto(x1-bisel,z1),Punto(cx,z1),Punto(x0+bisel,z1),Punto(x0,z1-bisel),Punto(x0,z0+bisel)};
                    var centro=Punto(cx,cz);
                    float holgura=centro.y-Asiento(centro);
                    var baseRoca=new Vector3[corona.Length];
                    var intermedia=new Vector3[corona.Length];
                    bool volado=BovedaOPatio(centro,out var interior,out var vuelo);
                    bool paso=false;
                    for(int i=0;i<corona.Length;i++)
                    {
                        var p=corona[i];var radial=CumbresHorizontal(p-centro).normalized;
                        float lecho=Asiento(p);
                        float hueco=Mathf.Max(0,p.y-lecho);
                        holgura=Mathf.Max(holgura,hueco);
                        if(volado)
                        {
                            intermedia[i]=p+interior*(vuelo*.18f)-Vector3.up*.10f;
                            baseRoca[i]=p+interior*(vuelo+.08f)-Vector3.up*.28f;
                            continue;
                        }
                        float avance=Mathf.Min(.29f,hueco*.075f);
                        baseRoca[i]=p+radial*avance;
                        baseRoca[i].y=Mathf.Min(p.y-.06f,Mathf.Min(lecho,Asiento(baseRoca[i]))-.13f);
                        float fino=Mathf.Min((p.y-baseRoca[i].y)*.80f,.41f+.13f*CuRuido(p.x,p.z,3));
                        intermedia[i]=p+radial*Mathf.Min(.095f,fino*.14f)-Vector3.up*fino;
                        paso|=HayPasoDebajo(baseRoca[i]+Vector3.up*(p.y-baseRoca[i].y),baseRoca[i].y);
                    }
                    if(holgura<.105f || paso)continue;
                    var caras=new CumbresCaras(2);
                    // El pretil puede llevar una escala longitudinal para alcanzar su siguiente poste.
                    // Guardar en su propio marco evita cizallar la piedra al adjuntarla a esa escala.
                    for(int i=0;i<corona.Length;i++)
                    {
                        corona[i]=f.transform.InverseTransformPoint(corona[i]);
                        intermedia[i]=f.transform.InverseTransformPoint(intermedia[i]);
                        baseRoca[i]=f.transform.InverseTransformPoint(baseRoca[i]);
                    }
                    CarasDeBase(caras,corona,intermedia,baseRoca);
                    var baseColocada=caras.Instalar("Cumbres_Risco_Asiento_"+(++corregidos).ToString("D3")+"_"+f.name,raices,materiales,false);
                    baseColocada.transform.SetParent(f.transform,false);
                    if(volado)baseColocada.GetComponent<MeshRenderer>().sharedMaterials=new[]{piedra,piedra};
                }
                // El pie antiguo terminaba en una misma cota aun cuando el macizo pasaba
                // varios metros por debajo. Un estrato continuo enlaza cada paño con su ladera.
                foreach(var t in plano.terrazas)
                {
                    var cantera=new CumbresCaras(1);
                    for(int i=0;i<t.puntos.Length;i++)
                    {
                        var a=t.puntos[i].mundo;var b=t.puntos[(i+1)%t.puntos.Length].mundo;
                        var normal=CumbresDerecha(b-a);
                        if(CuEnPatio((a+b)*.5f+normal*.06f,t.puntos))normal=-normal;
                        int n=Math.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/.65f));
                        var arr=new Vector3[2];var ensanche=new Vector3[2];var pie=new Vector3[2];
                        for(int j=0;j<n;j++)
                        {
                            for(int l=0;l<2;l++)
                            {
                                var pos=Vector3.Lerp(a,b,(j+l)/(float)n);
                                pos.y=t.cotaPie+.025f;
                                arr[l]=pos-normal*.012f;
                                float bajo=CuSueloNatural(pos,plano)-.24f;
                                float alt=Mathf.Max(.03f,pos.y-bajo);
                                ensanche[l]=pos+normal*Mathf.Min(.21f,.12f*alt)-Vector3.up*(alt*.36f);
                                pie[l]=pos+normal*Mathf.Min(.39f,.18f*alt);
                                pie[l].y=Mathf.Min(bajo,CuSueloNatural(pie[l],plano)-.25f);
                            }
                            var medio=(arr[0]+arr[1])*.5f;var cotaFondo=(pie[0].y+pie[1].y)*.5f;
                            if(cotaFondo>medio.y-.14f || HayPasoDebajo(medio,cotaFondo))continue;
                            bool fuera=Vector3.Dot(Vector3.Cross(arr[1]-arr[0],ensanche[1]-arr[0]),normal)>0;
                            if(fuera){cantera.Quad(0,arr[0],arr[1],ensanche[1],ensanche[0]);cantera.Quad(0,ensanche[0],ensanche[1],pie[1],pie[0]);}
                            else {cantera.Quad(0,arr[1],arr[0],ensanche[0],ensanche[1]);cantera.Quad(0,ensanche[1],ensanche[0],pie[0],pie[1]);}
                        }
                    }
                    cantera.Instalar("Cumbres_Risco_Arranque_"+t.id,raices,new[]{terreno},false);
                }
            }
            finally
            {
                foreach(var col in prestados)UnityEngine.Object.DestroyImmediate(col);
            }
            Debug.Log($"Cumbres: {corregidos} apoyos con lecho rebajado tras medir {muros.Length} paños y pilares.");
        }
    }
}
