using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [Serializable] class CuPigmento { public string kit,material,rgb; }
        [Serializable] class CuPaleta { public CuPigmento[] pigmentos; }

        sealed class CuModelo
        {
            public Mesh mesh;
            public Material[] materiales;
            public GameObject Colocar(Transform padre,string id,Vector3 mundo,float giro)
            {
                var obj=Group(id,padre).gameObject;
                obj.transform.SetPositionAndRotation(mundo,Quaternion.Euler(0,giro,0));
                obj.AddComponent<MeshFilter>().sharedMesh=mesh;
                obj.AddComponent<MeshRenderer>().sharedMaterials=materiales;
                return obj;
            }
        }

        const string CuDirectorioTexturas="Assets/_Project/Art/Textures/Cumbres/";
        static Material CuTraduce(CuPigmento p)
        {
            string k=p.material;
            string nom=k.StartsWith("Cum")?k.Substring(3):k;
            string path=CumbresMateriales+"/"+nom+" "+p.kit.Substring(8)+".mat";
            if(k=="TalCristalClaro" || k=="TalCristal")
            {
                var material=AssetDatabase.LoadAssetAtPath<Material>(path);
                var vidrio=Shader.Find("ElBosque/Cumbres/Vidrio del invernadero");
                if(!vidrio) throw new InvalidDataException("Falta el vidrio ámbar del invernadero.");
                if(!material){ material=new Material(vidrio);AssetDatabase.CreateAsset(material,path); }
                material.shader=vidrio;
                bool claro=k=="TalCristalClaro";
                material.SetColor("_Tinte",CumbresColor(claro?"ffae26":"ffd77c"));
                material.SetFloat("_Translucidez",claro?.46f:.62f);
                material.renderQueue=(int)UnityEngine.Rendering.RenderQueue.Transparent;
                material.SetShaderPassEnabled("ShadowCaster",false);
                EditorUtility.SetDirty(material);return material;
            }
            if(k.Contains("EcoCuerpo")||k.Contains("EcoSombra")||k.Contains("CristalFrio"))
            {
                var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
                var shader=Shader.Find("ElBosque/Subbosque/Memoria entre paredes");
                if(!shader) throw new InvalidDataException("No se encuentra el shader translúcido.");
                if(!mat){mat=new Material(shader);AssetDatabase.CreateAsset(mat,path);}
                bool vidrio=k.Contains("CristalFrio");
                var color=CumbresColor(p.rgb);
                mat.SetColor("_Mist",new Color(color.r,color.g,color.b,vidrio?.16f:.43f));
                mat.SetColor("_Edge",vidrio?new Color(.76f,.86f,.89f,.15f):new Color(.81f,.69f,1f,.35f));
                EditorUtility.SetDirty(mat);return mat;
            }
            var baseMat=CumbresMat(Path.GetFileNameWithoutExtension(path),p.rgb);
            bool vegetal=k.Contains("Acicula")||k.Contains("Hoja")||k.Contains("Flor")||k.Contains("Brote")||k.Contains("Petalo");
            if(k is "CumFlor" or "CumFlorAzul" or "CumCornAulaga") baseMat.SetFloat("_EscarchaFloral",.86f);
            bool acicula = (p.kit is "Cumbres_Pinar" or "Cumbres_Muestras" or "Cumbres_Naturaleza") &&
                (nom.StartsWith("Acicula",StringComparison.Ordinal) || nom is "PinoVerde" or "PinoOliva" or "PinoLuz" or "PinoBajo" or "PinoBroteSol" or "PinoNucleo");
            bool teja = (p.kit=="Cumbres_Campanarios" && nom is ("TejaArena" or "TejaClara" or "TejaMedia" or "TejaSombra")) ||
                (p.kit=="Cumbres_Taller" && nom is ("TalTeja" or "TalTejaRoja" or "TalTejaRosa" or "TalTejaSombra" or "TalTejaCanto"));
            if (acicula || teja)
            {
                baseMat.EnableKeyword("CUMBRES_NIEVE_ALTURA");
                baseMat.SetFloat("_PerfilDeNieve", acicula ? 2f : 1f);
            }
            if(vegetal || k.Contains("Pano") || k.Contains("Tela")) baseMat.SetFloat("_Cull",0);
            if(k.Contains("Fanal")||k=="CumLuz"||k.Contains("EcoLuz")||k.Contains("Ascua")||k.StartsWith("TalVentana"))
                baseMat.SetColor("_EmissionColor",CumbresColor(p.rgb).linear*(k.Contains("Eco")?.5f:.32f));
            CuAcabadoMaterial(baseMat,k);
            CuPigmentoTallado(baseMat,k);
            return baseMat;
        }

        static Dictionary<string,CuModelo> CuCargaModelos()
        {
            var ruta=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/CumbresEco/referencia/paleta-unity.json"));
            var tintas=JsonUtility.FromJson<CuPaleta>(File.ReadAllText(ruta)).pigmentos.ToDictionary(x=>x.kit+"/"+x.material);
            var resultado=new Dictionary<string,CuModelo>();var cache=new Dictionary<string,Material>();
            foreach(string guid in AssetDatabase.FindAssets("t:Model",new[]{Root+"/Art/Models/Cumbres"}))
            {
                var archivo=AssetDatabase.GUIDToAssetPath(guid);
                if(!archivo.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase)) continue;
                var kit=AssetDatabase.LoadAssetAtPath<GameObject>(archivo);
                foreach(var filtro in kit.GetComponentsInChildren<MeshFilter>(true))
                {
                    string clave=filtro.transform==kit.transform?filtro.sharedMesh.name:filtro.name;
                    var renderer=filtro.GetComponent<MeshRenderer>();
                    Material Traducir(Material m)
                    {
                        var claveMat=kit.name+"/"+(m?m.name:"(vacío)");
                        if(cache.TryGetValue(claveMat,out var copia)) return copia;
                        if(!tintas.TryGetValue(claveMat,out var tinta)) throw new InvalidDataException("Falta pigmento para "+claveMat);
                        return cache[claveMat]=CuTraduce(tinta);
                    }
                    resultado.Add(clave,new CuModelo{mesh=filtro.sharedMesh,materiales=renderer.sharedMaterials.Select(Traducir).ToArray()});
                }
            }
            return resultado;
        }

        static void CuColision(GameObject obj,string pieza)
        {
            var m=obj.GetComponent<MeshFilter>().sharedMesh;
            if(pieza.StartsWith("Pino_")||pieza=="Arbol_Dorado")
            {
                var tronco=obj.AddComponent<CapsuleCollider>();
                tronco.radius=pieza=="Arbol_Dorado"?.15f:.19f;
                tronco.height=m.bounds.size.y*.56f;
                tronco.center=Vector3.up*(tronco.height*.5f);
                return;
            }
            if(pieza.StartsWith("Campana_")||pieza.StartsWith("Raices_")||pieza.StartsWith("Disco_")||
               pieza=="Cortina_De_Liquen"||pieza=="Cesped_De_Altura"||pieza=="Aulaga_Florida"||pieza.StartsWith("Cojin_")||pieza.StartsWith("Flores_")||pieza=="Plataforma_De_Eco"||
               pieza=="Glifo_De_Pared"||pieza=="Veleta_De_La_Campanera"||pieza=="Tendedero_De_Dos_Panos") return;
            obj.AddComponent<MeshCollider>().sharedMesh=m;
        }

        static void CumbresMontarArte(Transform mundo,CumbresPlano plano,bool final,GameObject gato,Dictionary<string,CuModelo> modelos)
        {
            if(!final) {CumbresVolumenesBase(mundo,plano);return;}
            var fichas=plano.piezas.ToDictionary(x=>x.id);
            var grupos=new Dictionary<string,Transform>();
            var instancias=new Dictionary<string,GameObject>();
            var raiz=Group("Arquitectura, oficio y bosque",mundo);
            foreach(var s in plano.colocaciones)
            {
                if(s.pieza=="Escalera_Al_Taller") continue;
                if(s.pieza=="Cumbre_Nevada"||s.pieza=="Cascada_De_Cabecera"||s.pieza=="Cascada_Bajo_Puente") continue;
                if(!modelos.TryGetValue(s.pieza,out var forma)) throw new InvalidDataException("Falta modelo "+s.pieza+" para "+s.id);
                if(!grupos.TryGetValue(s.sector,out var sector)) grupos[s.sector]=sector=Group(s.sector,raiz);
                var go=forma.Colocar(sector,s.id,s.mundo,s.giroY);
                if(s.longitudEntrePostes>0 && (s.pieza=="Pasamano_De_Madera"||s.pieza=="Pasamano_De_Mirador"||s.pieza=="Valla_De_Camino"||s.pieza=="Pretil_De_Silleria"))
                    go.transform.localScale=new Vector3(s.longitudEntrePostes/fichas[s.pieza].tamano.x,1,1);
                CuColision(go,s.pieza);
                instancias.Add(s.id,go);
            }
            CumbresMontarHuellas(raiz,plano,(nombre,pos,giro)=>modelos[nombre].Colocar(raiz,nombre,pos,giro));
            CumbresSenales(raiz,plano,(nombre,pos,giro)=>modelos[nombre].Colocar(raiz,nombre,pos,giro));
            CumbresCerrarFlancos(raiz,plano,(nombre,pos,giro)=>modelos[nombre].Colocar(raiz,nombre,pos,giro));
            var marco=instancias["Porton_De_Raices"].transform;
            var roca=modelos["Pena_De_La_Gruta"].Colocar(marco.parent,"Pena_De_La_Gruta",marco.position+marco.forward*.62f,marco.eulerAngles.y);
            CuColision(roca,"Pena_De_La_Gruta");
            var haces=Group("Raíces blancas por la escalera",raiz);
            var modRaiz=modelos["Raices_En_La_Grada"];
            bool moduloMedidoUsado=false;
            Physics.SyncTransforms();
            // La raíz sigue los peldaños, se agarra al lado de la sillería que mira al jugador
            // y llega a la tapa de un pretil donde la hay. Su posición permanece física al orbitar.
            static bool EsBarandal(Collider col)
            {
                string n=col.name;
                return n.StartsWith("Cumbres_Borde_",StringComparison.Ordinal) || n.Contains("Pretil") ||
                    n.Contains("pretil") || n.Contains("Pasamano") || n.Contains("frente_") || n.Contains("baranda");
            }
            foreach(var haz in plano.hacesRaiz)
            {
                var ruta=plano.rutas.Single(r=>r.id==haz.ruta);
                var eje=ruta.puntos.Select(v=>v.mundo).ToArray();
                if(haz.puntos.Length!=eje.Length)throw new InvalidDataException("Los anclajes de "+haz.id+" deben corresponder a los vértices del vuelo.");
                var anclajes=new List<Vector3>();
                var inicia=eje.Min(v=>v.y);var elev=(eje.Max(v=>v.y)-inicia)/CumbresPeldaños(ruta.id);
                float distancia=0;
                for(int i=1;i<eje.Length;i++)
                {
                    var a=eje[i-1];var b=eje[i];var dir=CumbresHorizontal(b-a).normalized;
                    float largo=CumbresHorizontal(b-a).magnitude;
                    int segmentos=Mathf.Max(1,Mathf.RoundToInt(largo/1.16f));
                    for(int j=i==1?0:1;j<=segmentos;j++)
                    {
                        float f=j/(float)segmentos,suma=distancia+largo*f;
                        var centro=Vector3.Lerp(a,b,f);
                        var pExterior=Vector3.Lerp(haz.puntos[i-1].mundo,haz.puntos[i].mundo,f);
                        var der=CumbresDerecha(dir);
                        float signo=Vector3.Dot(pExterior-centro,der)<0?-1f:1f;
                        var lateral=der*signo;
                        if(j==segmentos && i+1<eje.Length) {
                            var bisectriz=(der+CumbresDerecha(eje[i+1]-b)).normalized;
                            if(bisectriz.sqrMagnitude>.2f)lateral=bisectriz*signo;
                        }
                        bool curvaCerrada=haz.ruta=="r05";
                        float huella=inicia+Mathf.Floor((centro.y-inicia+.0001f)/elev)*elev+.018f;
                        var ray=new Ray(new Vector3(centro.x,huella+.30f,centro.z),lateral);
                        var contacto=Physics.RaycastAll(ray,ruta.ancho*.5f+.50f,~0,QueryTriggerInteraction.Ignore)
                            .Where(h=>h.distance>.30f&&EsBarandal(h.collider)).OrderBy(h=>h.distance).FirstOrDefault();
                        float onda=.5f+.5f*Mathf.Cos(suma*(curvaCerrada?1.95f:1.38f)+(signo>0?.55f:2.14f));
                        float sube=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.22f,.92f,onda));
                        // Incluso al bajar por un peldaño quedan dos radios libres entre la hebra y el eje jugable.
                        float horizontal=Mathf.Max(.30f,ruta.ancho*.5f-(curvaCerrada?.21f:.17f)-(.15f*(1-onda)));
                        float y=huella+.078f;
                        if(contacto.collider) {
                            float cresta=huella+.48f;
                            var arriba=ray.origin+lateral*(contacto.distance+.055f)+Vector3.up*1.05f;
                            if(contacto.collider.Raycast(new Ray(arriba,Vector3.down),out var tapa,1.6f))cresta=tapa.point.y;
                            horizontal=Mathf.Lerp(Mathf.Min(horizontal,contacto.distance-.10f),contacto.distance-.028f,sube);
                            y=Mathf.Lerp(y,Mathf.Clamp(cresta+.043f,huella+.19f,huella+.64f),sube);
                        }
                        var lugar=centro+lateral*horizontal;lugar.y=y;
                        anclajes.Add(lugar);
                    }
                    distancia+=largo;
                }
                for(int k=1;k<anclajes.Count;k++)
                {
                    var a=anclajes[k-1];var b=anclajes[k];var delta=b-a;
                    if(delta.sqrMagnitude<.0004f)continue;
                    var giro=Quaternion.LookRotation(delta,Vector3.up);
                    var pie=(a+b)*.5f-giro*Vector3.up*.088f;
                    string id="raiz_grada_"+haz.id+"_"+k;
                    // La pieza de inventario es el primer tramo real. Su interacción de repliegue
                    // se registra una sola vez igual que la de todos los módulos restantes.
                    var go=moduloMedidoUsado?modRaiz.Colocar(haces,id,pie,0):instancias["Raices_En_La_Grada"];
                    if(moduloMedidoUsado)instancias.Add(id,go);
                    else {go.transform.SetParent(haces,true);moduloMedidoUsado=true;}
                    go.transform.SetPositionAndRotation(pie,giro);
                    go.transform.localScale=new Vector3(1,1,(delta.magnitude+.030f)/1.64f);
                }
                if(haz.id=="subida_der")
                {
                    // Un brote se desprende de la raíz derecha y busca las juntas de tres peldaños.
                    // En el punto de horquilla se divide en dos dedos bajos con diámetro decreciente.
                    Vector3 Junta(int tramo,float f,float lateral,float despegue)
                    {
                        var c=Vector3.Lerp(eje[tramo-1],eje[tramo],f);
                        c+=CumbresDerecha(eje[tramo]-eje[tramo-1])*lateral;
                        c.y=inicia+Mathf.Floor((c.y-inicia+.0001f)/elev)*elev+.018f+despegue;
                        return c;
                    }
                    void Ramal(string id,Vector3 a,Vector3 b,float grueso)
                    {
                        var delta=b-a;var giro=Quaternion.LookRotation(delta,Vector3.up);
                        var pie=(a+b)*.5f-giro*Vector3.up*(.088f*grueso);
                        var go=modRaiz.Colocar(haces,id,pie,0);
                        go.transform.SetPositionAndRotation(pie,giro);
                        go.transform.localScale=new Vector3(grueso,grueso,(delta.magnitude+.018f)/1.64f);
                        instancias.Add(id,go);
                    }
                    var nace=anclajes.OrderBy(v=>CumbresHorizontal(v-eje[3]).sqrMagnitude).First();
                    var codo=Junta(3,.35f,.38f,.064f);
                    var horquilla=Junta(2,.70f,-.045f,.050f);
                    var puntaIzquierda=Junta(2,.10f,-.39f,.031f);
                    var puntaDerecha=Junta(1,.82f,.18f,.023f);
                    Ramal("raiz_grada_horquilla_nace",nace,codo,.81f);
                    Ramal("raiz_grada_horquilla_codo",codo,horquilla,.67f);
                    Ramal("raiz_grada_horquilla_izquierda",horquilla,puntaIzquierda,.45f);
                    Ramal("raiz_grada_horquilla_derecha",horquilla,puntaDerecha,.32f);
                }
            }
            CuVegetacionDeCornisa(raiz,plano,modelos);
            CuAcabadosEnElMundo(raiz,plano,instancias["Casa_De_La_Chimenea"],instancias["Invernadero_De_Laton"]);
            CuAsentarCanteria(raiz,plano);
            CumbresInteracciones(mundo,gato,instancias);
            PrepareNaraTower(mundo);
        }
    }
}
