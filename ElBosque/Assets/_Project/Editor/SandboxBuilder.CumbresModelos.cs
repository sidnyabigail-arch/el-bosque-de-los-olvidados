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
            if(k.Contains("EcoCuerpo")||k.Contains("EcoSombra")||k=="TalCristalClaro"||k=="TalCristal"||k.Contains("CristalFrio"))
            {
                var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
                var shader=Shader.Find("ElBosque/Subbosque/Memoria entre paredes");
                if(!shader) throw new InvalidDataException("No se encuentra el shader translúcido.");
                if(!mat){mat=new Material(shader);AssetDatabase.CreateAsset(mat,path);}
                bool vidrio=k=="TalCristalClaro"||k=="TalCristal"||k.Contains("CristalFrio");
                var color=CumbresColor(p.rgb);
                mat.SetColor("_Mist",new Color(color.r,color.g,color.b,vidrio?.16f:.43f));
                mat.SetColor("_Edge",vidrio?new Color(.76f,.86f,.89f,.15f):new Color(.81f,.69f,1f,.35f));
                EditorUtility.SetDirty(mat);return mat;
            }
            var baseMat=CumbresMat(Path.GetFileNameWithoutExtension(path),p.rgb);
            bool vegetal=k.Contains("Acicula")||k.Contains("Hoja")||k.Contains("Flor")||k.Contains("Brote")||k.Contains("Petalo");
            if(vegetal || k.Contains("Pano") || k.Contains("Tela")) baseMat.SetFloat("_Cull",0);
            if(k.Contains("Fanal")||k=="CumLuz"||k.Contains("EcoLuz")||k.Contains("Ascua")||k.StartsWith("TalVentana"))
                baseMat.SetColor("_EmissionColor",CumbresColor(p.rgb).linear*(k.Contains("Eco")?.5f:.32f));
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

        static void CumbresMontarArte(Transform mundo,CumbresPlano plano,bool final,GameObject gato)
        {
            if(!final) {CumbresVolumenesBase(mundo,plano);return;}
            var modelos=CuCargaModelos();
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
                if(s.longitudEntrePostes>0 && (s.pieza=="Pasamano_De_Madera"||s.pieza=="Valla_De_Camino"||s.pieza=="Pretil_De_Silleria"))
                    go.transform.localScale=new Vector3(s.longitudEntrePostes/fichas[s.pieza].tamano.x,1,1);
                CuColision(go,s.pieza);
                instancias.Add(s.id,go);
            }
            CumbresMontarHuellas(raiz,plano,(nombre,pos,giro)=>modelos[nombre].Colocar(raiz,nombre,pos,giro));
            CumbresCerrarFlancos(raiz,plano,(nombre,pos,giro)=>modelos[nombre].Colocar(raiz,nombre,pos,giro));
            var marco=instancias["Porton_De_Raices"].transform;
            var roca=modelos["Pena_De_La_Gruta"].Colocar(marco.parent,"Pena_De_La_Gruta",marco.position+marco.forward*.62f,marco.eulerAngles.y);
            CuColision(roca,"Pena_De_La_Gruta");
            var haces=Group("Raíces blancas por la escalera",raiz);
            foreach(var haz in plano.hacesRaiz)
            {
                var mod=modelos["Raices_En_La_Grada"];
                for(int i=1;i<haz.puntos.Length;i++)
                {
                    Vector3 a=haz.puntos[i-1].mundo,b=haz.puntos[i].mundo,delta=b-a;
                    int n=Mathf.Max(1,Mathf.RoundToInt(delta.magnitude/mod.mesh.bounds.size.z));
                    for(int j=0;j<n;j++)
                    {
                        string id="raiz_grada_"+haz.id+"_"+i+"_"+j;
                        var go=mod.Colocar(haces,id,Vector3.Lerp(a,b,(j+.5f)/n),0);
                        go.transform.rotation=Quaternion.LookRotation(delta,Vector3.up);
                        go.transform.localScale=new Vector3(1,1,delta.magnitude/(n*mod.mesh.bounds.size.z));
                        instancias.Add(id,go);
                    }
                }
            }
            CuVegetacionDeCornisa(raiz,plano,modelos);
            CumbresInteracciones(mundo,gato,instancias);
        }
    }
}
