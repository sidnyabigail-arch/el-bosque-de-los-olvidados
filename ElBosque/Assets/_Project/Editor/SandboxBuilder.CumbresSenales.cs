using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Las marcas se miden en la pintura v3 de 1536 x 1024: la barra es el punto de un pendón,
        // la luz de la mecha es el punto de un farol. Las ménsulas sí se fijan a las obras reales.
        static void CumbresSenales(Transform raiz,CumbresPlano plano,Func<string,Vector3,float,GameObject> colocar)
        {
            var senales=Group("Pendones y luces del camino",raiz);
            var colocadas=plano.colocaciones.ToDictionary(i=>i.id);
            var fichas=plano.piezas.ToDictionary(p=>p.id);
            var existentes=raiz.GetComponentsInChildren<Transform>(true)
                .Where(t=>colocadas.ContainsKey(t.name)).GroupBy(t=>t.name).ToDictionary(g=>g.Key,g=>g.First());
            var pilaresUsados=new HashSet<string>();
            var cam=plano.camara;
            Vector3 DesdeMarca(float u,float v,float y)
            {
                float distancia=cam.f*(cam.posicion.y-y)/(v-cam.horizonte);
                return new Vector3(cam.posicion.x+(u-cam.ancho*.5f)*distancia/cam.f,y,cam.posicion.z+distancia);
            }
            GameObject Modelo(string pieza,string nombre,Vector3 pie,float giro)
            {
                GameObject o=colocar(pieza,pie,giro);o.name=nombre;o.transform.SetParent(senales,true);return o;
            }
            void Madero(string nombre,Vector3 a,Vector3 b,float grueso)
            {
                Vector3 hacia=b-a;
                var p=Modelo("Poste_De_Madera",nombre,a,0).transform;
                p.rotation=Quaternion.FromToRotation(Vector3.up,hacia.normalized);
                p.localScale=new Vector3(grueso/.20f,hacia.magnitude/1.13f,grueso/.20f);
            }
            void Luz(string nombre,Vector3 centro)
            {
                var o=Group(nombre,senales);o.position=centro;
                var l=o.gameObject.AddComponent<Light>();l.type=LightType.Point;
                l.color=new Color(1f,.64f,.26f);l.intensity=.88f;l.range=2.7f;l.shadows=LightShadows.None;
            }
            void PendonEnPuente(string id,string nombre,float u,float v)
            {
                var a=colocadas[id];var caja=fichas[id].tamano;var rot=Quaternion.Euler(0,a.giroY,0);
                Vector3 der=rot*Vector3.right,hacia=rot*Vector3.forward;
                Vector3 filo=a.mundo-hacia*(caja.z*.5f+.115f);
                float px=u-cam.ancho*.5f;
                float x=(px*(filo.z-cam.posicion.z)-cam.f*(filo.x-cam.posicion.x))/(cam.f*der.x-px*der.z);
                Vector3 barra=filo+der*x;
                barra.y=cam.posicion.y-(v-cam.horizonte)*(barra.z-cam.posicion.z)/cam.f;
                Modelo("Estandarte_De_Campana",nombre,barra-Vector3.up*2.285f,a.giroY);
                foreach(int lado in new[]{-1,1})
                {
                    var punta=barra+der*(lado*.47f);
                    var pie=filo+der*Mathf.Clamp(x+lado*.47f,-caja.x*.5f+.14f,caja.x*.5f-.14f)+hacia*.19f;
                    var cima=pie;cima.y=punta.y;
                    pie.y=Mathf.Min(a.mundo.y-.20f,cima.y-.32f);
                    string herraje=nombre+(lado<0?" · ménsula oeste":" · ménsula este");
                    Madero(herraje,pie,cima,.11f);Madero(herraje+" · vuelo",cima,punta,.09f);
                }
            }
            void PieDeBandera(string nombre,Vector3 barra,float giro,float piso,bool dosPostes,float ladoPoste=-.54f)
            {
                var rot=Quaternion.Euler(0,giro,0);
                foreach(float x in dosPostes?new[]{-.52f,.52f}:new[]{ladoPoste})
                {
                    var superior=barra+rot*new Vector3(x,.085f,.075f);
                    var pie=superior;pie.y=piso-.045f;
                    Madero(nombre+(x<0?" · mástil oeste":" · mástil este"),pie,superior,.16f);
                }
                var este=barra+rot*new Vector3(.60f,.052f,.075f);
                var oeste=barra+rot*new Vector3(-.64f,.074f,.075f);
                Madero(nombre+" · travesaño",oeste,este,.095f);
            }
            void FarolMadera(string nombre,float u,float v,float piso,float giro,bool iluminar,string poste=null)
            {
                // La mecha del modelo está a X=.44 e Y=2.02 del pivote; el pie del poste es X=-.45.
                Vector3 centro=DesdeMarca(u,v,piso+2.02f);
                Vector3 pie=centro-Quaternion.Euler(0,giro,0)*new Vector3(.44f,2.02f,0);
                if(poste!=null)
                {
                    var apoyo=colocadas[poste];
                    pie=apoyo.mundo-Quaternion.Euler(0,giro,0)*new Vector3(-.45f,0,0);
                    if(existentes.TryGetValue(poste,out var anterior))
                    {
                        var madera=anterior.GetComponent<MeshRenderer>();if(madera)madera.enabled=false;
                    }
                    centro=pie+Quaternion.Euler(0,giro,0)*new Vector3(.44f,2.02f,0);
                }
                Modelo("Farol_De_Brazo",nombre,pie,giro);
                if(iluminar)Luz(nombre+" · mecha",centro);
            }
            void FarolPiedra(string nombre,float u,float v,float piso,bool iluminar,string pilar=null,Vector3? baseReal=null)
            {
                var centro=DesdeMarca(u,v,piso+1.52f);
                var pie=baseReal??(centro-Vector3.up*1.52f);
                // Sustituir visualmente el pilar de la baranda cuando la pintura señala ese mismo apoyo.
                // Se mantiene su nombre, colisión original y enlace a los dos tramos vecinos.
                var vecino=plano.colocaciones.Where(p=>p.pieza=="Pilar_De_Pretil" && !pilaresUsados.Contains(p.id) &&
                    existentes.ContainsKey(p.id) && Mathf.Abs(p.mundo.y-piso)<.39f)
                    .OrderBy(p=>(p.mundo-pie).sqrMagnitude).FirstOrDefault();
                float giro=0;
                if(pilar!=null)vecino=colocadas[pilar];
                if(vecino!=null && (pilar!=null || Vector3.Distance(vecino.mundo,pie)<.74f))
                {
                    pilaresUsados.Add(vecino.id);pie=vecino.mundo;giro=vecino.giroY;
                    var viejo=existentes[vecino.id].GetComponent<MeshRenderer>();
                    if(viejo)viejo.enabled=false;
                }
                Modelo("Pilar_Linterna",nombre,pie,giro);
                if(iluminar)Luz(nombre+" · mecha",pie+Vector3.up*1.52f);
            }

            PendonEnPuente("Puente_Bajo","Pendón de la anilla",783,554);
            PendonEnPuente("Puente_Bajo","Pendón bajo el atajo",988,545);
            PendonEnPuente("Puente_Alto","Pendón de las cadenas",729,278);
            PendonEnPuente("Puente_Alto","Pendón del taller",900,291);
            // El estandarte de la escalinata ya está montado por su id original; sólo faltan sus dos postes.
            var existente=colocadas["Estandarte_De_Campana"];
            PieDeBandera("Pendón de la escalinata",existente.mundo+Vector3.up*2.285f,existente.giroY,0,true);
            // A la izquierda del paño la pintura cae fuera del polígono. El poste encaja en tierra
            // a la derecha y el travesaño vuela hacia el pino; el paño conserva su marca de pantalla.
            Vector3 barraPino=new Vector3(-5.50f,1.10f,3.125f)-Quaternion.Euler(0,-7,0)*new Vector3(.54f,0,.075f);
            barraPino.y=cam.posicion.y-(568-cam.horizonte)*(barraPino.z-cam.posicion.z)/cam.f;
            Modelo("Estandarte_De_Campana","Pendón del pino de la terraza baja",barraPino-Vector3.up*2.285f,-7);
            PieDeBandera("Pendón del pino de la terraza baja",barraPino,-7,1.10f,false,.54f);

            // Las dos linternas sobre cada uno de la reja del atajo y el portón de tres discos son del modelo.
            FarolPiedra("Farol de la anilla",785,518,1.75f,true,"puente_bajo_sur_p02");
            FarolPiedra("Farol de la cornisa baja",894,492,1.75f,false,"puente_bajo_norte_p04");
            FarolPiedra("Farol sobre la jamba de cadenas",696,266,3.8f,false,"puente_alto_sur_p00");
            FarolPiedra("Farol de la salida del puente alto",948,261,3.8f,true,"puente_alto_sur_p07");
            FarolPiedra("Farol de la terraza media",503,402,3.10f,true,"media_frente_oeste_p03");
            FarolPiedra("Farol de la primera espadana",605,573,1.10f,false,baseReal:new Vector3(1.625f,1.10f,5.625f));
            FarolPiedra("Farol occidental de la gruta cerrada",1218,733,.65f,true,baseReal:new Vector3(19.25f,.65f,-5.25f));
            FarolMadera("Farol del pino de entrada",304,684,0,9,true,"entrada_lado_oeste_p04");
            FarolMadera("Farol del glifo de ascenso",628,132,4.80f,10,false);
            FarolMadera("Farol al llegar a casa de Nara",1073,246,3.98f,8,true);
            // La lámpara del acceso principal y el pilar oriental de la gruta se colocaron desde el plano.
            var entrada=colocadas["Farol_De_Brazo"];Luz("Luz del sendero de entrada",
                entrada.mundo+Quaternion.Euler(0,entrada.giroY,0)*new Vector3(.44f,2.02f,0));
        }
    }
}
