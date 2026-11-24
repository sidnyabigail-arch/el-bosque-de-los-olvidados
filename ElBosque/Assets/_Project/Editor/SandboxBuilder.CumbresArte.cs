using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // En la versión de trazado sólo permanecen plantillas métricas; la versión con arte usa FBX 1:1.
        static void CumbresMontarArte(Transform mundo,CumbresPlano plano,bool final,GameObject gato)
        {
            if(final) throw new InvalidOperationException("Todavía no están importados todos los kits de Cumbres. El menú de trazado permite abrir la versión de trabajo.");
            var muestras=Group("Volúmenes de referencia del trazado",mundo);
            var tiza=CumbresMat("Plantilla de caliza","cbb9b4");
            var teja=CumbresMat("Plantilla de la cubierta","a16c56");
            var hierro=CumbresMat("Plantilla de compuerta","69667a");
            var bronce=CumbresMat("Plantilla de campana","c79753");
            var banco=CumbresMat("Plantilla de madera","916b4f");
            var fichas=plano.piezas.ToDictionary(a=>a.id);
            foreach(var sitio in plano.colocaciones)
            {
                var ficha=fichas[sitio.pieza];
                if(sitio.tipo!="modelo") continue;
                bool casa=sitio.pieza.StartsWith("Torre_") || sitio.pieza.StartsWith("Casa_") || sitio.pieza.StartsWith("Invernadero");
                bool arco=sitio.pieza.StartsWith("Espadana_") || sitio.pieza=="Porton_De_Raices";
                bool llaves=sitio.pieza.StartsWith("Campana_") || sitio.pieza.StartsWith("Atril_");
                bool puerta=sitio.pieza=="Rastrillo_De_Tambor" || sitio.pieza=="Porton_Con_Cadenas" || sitio.pieza=="Reja_Del_Atajo" || sitio.pieza=="Porton_De_Tres_Discos";
                if(!(casa || arco || llaves || puerta)) continue;
                Transform padre=Group(sitio.id,muestras);
                padre.position=sitio.mundo;
                padre.rotation=Quaternion.Euler(0,sitio.giroY,0);
                var tam=ficha.tamano;
                Vector3 centro=ficha.centroCajaLocal;
                void Bloque(string nombre,Vector3 pos,Vector3 dimensiones,Material mat,PrimitiveType tipo=PrimitiveType.Cube)
                {
                    var g=GameObject.CreatePrimitive(tipo);
                    UnityEngine.Object.DestroyImmediate(g.GetComponent<Collider>());
                    g.name=nombre;
                    g.transform.SetParent(padre,false);
                    g.transform.localPosition=pos;
                    g.transform.localScale=dimensiones;
                    g.GetComponent<Renderer>().sharedMaterial=mat;
                }
                if(arco || puerta) {
                    float jambas=tam.x*.16f;
                    foreach(var s in new[]{-1,1})
                        Bloque("Jamba",centro+new Vector3(s*(tam.x-jambas)*.5f,-.06f*tam.y,0),
                            new Vector3(jambas,tam.y*.88f,tam.z),arco?tiza:hierro);
                    Bloque("Dintel",centro+Vector3.up*.38f*tam.y,new Vector3(tam.x,.24f*tam.y,tam.z),arco?teja:hierro);
                } else if(casa) {
                    Bloque("Cuerpo",centro-Vector3.up*.09f*tam.y,new Vector3(.92f*tam.x,.82f*tam.y,.92f*tam.z),tiza);
                    Bloque("Gálibo de alero",centro+Vector3.up*.36f*tam.y,new Vector3(tam.x,tam.y*.22f,tam.z),teja);
                } else Bloque(sitio.pieza,centro,tam,sitio.pieza.StartsWith("Campana")?bronce:banco);
            }
        }
    }
}
