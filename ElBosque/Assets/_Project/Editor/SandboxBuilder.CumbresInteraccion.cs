using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Regiones.Cumbres;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;
using PuntoDeUso = ElBosque.Regiones.Cumbres.CumbresPunto;
using HojaMovil = ElBosque.Regiones.Cumbres.CumbresCierre;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void CumbresInteracciones(Transform mundo,GameObject gato,Dictionary<string,GameObject> colocadas)
        {
            CumbresPlano plano=CumbresLeerPlano();
            var tipos=plano.piezas.ToDictionary(p=>p.id);
            var instancias=plano.colocaciones.ToDictionary(p=>p.id);
            var estaciones=plano.estaciones.ToDictionary(p=>p.id,p=>p.mundo);
            var contactos=plano.contactos.ToDictionary(p=>p.id,p=>p.mundo);
            var vanos=plano.cierres.ToDictionary(p=>p.id);
            Transform sistemas=mundo.gameObject.scene.GetRootGameObjects().Select(o=>o.transform).Single(o=>o.name=="Sistemas");
            UIDocument hud=sistemas.GetComponentInChildren<HudView>(true).GetComponent<UIDocument>();
            var interactor=gato.GetComponent<Interactor>();
            var pulse=gato.GetComponent<ResonancePulse>();
            if(!interactor || !pulse || !hud.GetComponent<NotebookView>())
                throw new InvalidOperationException("Cumbres necesita el Interactor, el pulso original y el cuaderno del gato.");
            var recorrido=Group("Campanas y mecanismos de las Cumbres",mundo).gameObject.AddComponent<CumbresRecorrido>();

            GameObject Pieza(string id)
            {
                if(!colocadas.TryGetValue(id,out var go) || !go)
                    throw new InvalidOperationException("El montaje de Cumbres no instanció "+id+".");
                return go;
            }
            Collider[] Colisiones(string id)
            {
                GameObject go=Pieza(id);
                // Las hojas viajan entre jambas. Usar el cuerpo que cierra, sin enganchar la cápsula
                // en el reverso de un tablón, un remache decorativo o las puntas del peine.
                var forma=tipos[instancias[id].pieza];
                foreach(var malla in go.GetComponents<MeshCollider>())
                    UnityEngine.Object.DestroyImmediate(malla);
                var col=go.AddComponent<BoxCollider>();
                // Dimensiones y pivote locales medidos en la madera; el gato atraviesa en ambas direcciones.
                col.size=forma.tamano; col.center=forma.centroCajaLocal;
                return new Collider[]{col};
            }
            void Registrar(string nombre,params Collider[][] grupos)
            {
                var registro=Group("Vano · "+nombre,recorrido.transform).gameObject.AddComponent<CumbresBarrera>();
                registro.Configurar(nombre,grupos.SelectMany(x=>x).Distinct().ToArray());
            }
            HojaMovil Movimiento(string id,string flag,Vector3 delta,Vector3 bisagra,float grados)
            {
                var c=Pieza(id).AddComponent<HojaMovil>(); c.Configurar(flag,delta,bisagra,grados); return c;
            }
            void Uso(string id,AccionCumbres tipo,int indice,Vector3 ubicacion,float cota,int prioridad=0,Transform soporte=null)
            {
                GameObject objeto=Pieza(id);
                Transform punto=Group("Punto de interacción · "+tipo,soporte ? soporte : objeto.transform); punto.position=ubicacion;
                var accion=objeto.AddComponent<PuntoDeUso>(); accion.Configurar(recorrido,tipo,indice,punto,cota);
                Set(accion,"priority",property=>property.intValue=prioridad);
            }

            string[] bronces={"Campana_Baja","Campana_Media","Campana_Alta"};
            string[] atriles={"Atril_Bajo","Atril_Medio","Atril_Alto"};
            string[] fachadas={"Espadana_Baja","Espadana_Media","Espadana_Alta"};
            string[] ruedas={"Disco_Oficio_1","Disco_Oficio_2","Disco_Oficio_3"};
            recorrido.Configurar(interactor,pulse,hud,bronces.Select(id=>Pieza(id).transform).ToArray(),
                ruedas.Select(id=>Pieza(id).transform).ToArray());
            for (int i=0;i<bronces.Length;i++)
            {
                Vector3 puesto=estaciones["atril"+(i+1)];
                Transform atril=Pieza(atriles[i]).transform;
                Vector3 frente=Vector3.ProjectOnPlane(puesto-atril.position,Vector3.up).normalized;
                Uso(atriles[i],AccionCumbres.Atril,i,atril.position+frente*.55f+Vector3.up*.68f,puesto.y);
                var fachada=Pieza(fachadas[i]).transform;
                Vector3 cuerda=Pieza(bronces[i]).transform.position-fachada.forward*.38f;
                cuerda.y=puesto.y+.65f;
                Uso(fachadas[i],AccionCumbres.Campana,i,cuerda,puesto.y);
            }
            Movimiento("Peine_Del_Rastrillo",CumbresRecorrido.ClaveCampana(0),Vector3.up*2.4f,Vector3.zero,0);
            Movimiento("Hoja_Encadenada",CumbresRecorrido.ClaveCampana(1),Vector3.zero,Vector3.left*1.07f,-106f);
            Movimiento("Hoja_Del_Puente_Alto",CumbresRecorrido.ClaveCampana(2),Vector3.right*2.40f,Vector3.zero,0);
            Movimiento("Hoja_Atajo_Izquierda",CumbresRecorrido.Atajo,Vector3.zero,Vector3.zero,-118);
            Movimiento("Hoja_Atajo_Derecha",CumbresRecorrido.Atajo,Vector3.zero,Vector3.zero,118);
            Movimiento("Hoja_De_Nara",CumbresRecorrido.Puerta,Vector3.zero,Vector3.zero,-106);
            Registrar("rastrillo",Colisiones("Peine_Del_Rastrillo"));
            Registrar("cadenas",Colisiones("Hoja_Encadenada"));
            Registrar("discos",Colisiones("Hoja_Del_Puente_Alto"));
            Collider[] cerrojo=Pieza("Candado_De_Campana").GetComponentsInChildren<Collider>(true).Where(c=>c.enabled && !c.isTrigger).ToArray();
            Registrar("atajo",Colisiones("Hoja_Atajo_Izquierda"),Colisiones("Hoja_Atajo_Derecha"),cerrojo);
            Registrar("torre",Colisiones("Hoja_De_Nara"));
            Pieza("Candado_De_Campana").transform.SetParent(Pieza("Hoja_Atajo_Derecha").transform,true);
            var palanca=Pieza("Palanca_De_Retorno").transform;
            Vector3 meseta=estaciones["palanca"];
            Vector3 haciaMeseta=Vector3.ProjectOnPlane(meseta-palanca.position,Vector3.up).normalized;
            Uso("Palanca_De_Retorno",AccionCumbres.Palanca,0,palanca.position+haciaMeseta*1.07f+Vector3.up*.70f,meseta.y);
            Vector3 pie=estaciones["pie_retorno"],centro=vanos["atajo"].mundo;
            Uso("Candado_De_Campana",AccionCumbres.Candado,0,centro+(pie-centro).normalized*.30f+Vector3.up*.58f,pie.y);

            Vector3 anilla=contactos["lazo_de_anilla"];
            Uso("Poste_Con_Anilla",AccionCumbres.Anilla,0,anilla,estaciones["usar_anilla"].y);
            foreach (var par in colocadas.Where(k=>k.Key=="Raices_En_La_Grada" || k.Key.StartsWith("raiz_grada_",StringComparison.Ordinal)))
            {
                // La raíz vuelve al borde contra el que crece, siguiendo la tangente de la ruta de su haz.
                Vector3 masCercano=CumbresCentroCercano(par.Value.transform.position,plano.rutas.Where(r=>r.id=="r05"||r.id=="r06"));
                Vector3 exterior=Vector3.ProjectOnPlane(par.Value.transform.position-masCercano,Vector3.up).normalized;
                Vector3 delta=par.Value.transform.InverseTransformDirection(exterior*.26f+Vector3.down*.21f);
                Movimiento(par.Key,CumbresRecorrido.Raices,delta,Vector3.zero,0);
            }
            foreach(string id in new[]{"tabla_oeste_2","tabla_oeste_4"})
            {
                var tablon=Pieza(id);
                foreach(var c in tablon.GetComponentsInChildren<Collider>(true)) c.enabled=false;
                tablon.AddComponent<CumbresTablon>().Configurar(recorrido);
            }
            Vector3 mando=contactos["ruedas_del_oficio"], pieTorre=estaciones["usar_discos_oficio"];
            var mecanismo=Pieza("Mecanismo_Del_Oficio").transform;
            for(int i=0;i<ruedas.Length;i++)
            {
                // Las ruedas visibles están a 2,23 m. La interacción está en la varilla baja de cada tambor.
                float lateral=Vector3.Dot(Pieza(ruedas[i]).transform.position-mecanismo.position,mecanismo.right);
                Vector3 punto=mando+mecanismo.right*lateral;
                Uso(ruedas[i],AccionCumbres.Disco,i,punto,pieTorre.y,1,mecanismo);
            }
            Uso("Mecanismo_Del_Oficio",AccionCumbres.Firma,0,mando-mecanismo.forward*.07f,pieTorre.y,-1);
            Vector3 roca=vanos["gruta"].mundo;
            var tapia=Group("Raíces trabadas · paso exterior",Pieza("Porton_De_Raices").transform);
            tapia.position=roca;
            var fijo=tapia.gameObject.AddComponent<BoxCollider>();
            fijo.center=Vector3.up*1.3f; fijo.size=new Vector3(vanos["gruta"].anchoLibre+.10f,2.6f,.32f);
            Registrar("gruta",new Collider[]{fijo},Pieza("Raices_Del_Porton").GetComponentsInChildren<Collider>(true).Where(c=>c.enabled&&!c.isTrigger).ToArray());
            Uso("Porton_De_Raices",AccionCumbres.Gruta,0,roca+Vector3.up*.58f-Vector3.forward*.38f,roca.y);

            var saves=sistemas.GetComponent<SaveSystem>();
            if(!saves)
            {
                saves=sistemas.gameObject.AddComponent<SaveSystem>();
                var baseDatos=AssetDatabase.LoadAssetAtPath<GameDatabase>(DataFolder+"/GameDatabase.asset");
                if(!baseDatos) throw new InvalidOperationException("No se encuentra el catálogo existente de pruebas.");
                SetRef(saves,"database",baseDatos); SetRef(saves,"player",gato.GetComponent<CatMotor>());
                SetRef(saves,"director",gato.scene.GetRootGameObjects().SelectMany(o=>o.GetComponentsInChildren<CameraDirector>(true)).Single());
                SetRef(saves,"input",gato.GetComponent<PlayerInputReader>());
                SetString(saves,"fileName","cumbres_eco.json"); SetString(saves,"layout","cumbres-exterior-v3");
            }
        }

        static Vector3 CumbresCentroCercano(Vector3 punto,IEnumerable<CumbresRuta> rutas)
        {
            Vector3 mejor=punto; float distancia=float.PositiveInfinity;
            foreach(var ruta in rutas)
                for(int i=1;i<ruta.puntos.Length;i++)
                {
                    Vector3 a=ruta.puntos[i-1].mundo,b=ruta.puntos[i].mundo,ab=b-a;
                    Vector3 sobre=a+ab*Mathf.Clamp01(Vector3.Dot(punto-a,ab)/Mathf.Max(.0001f,ab.sqrMagnitude));
                    float distancia2=(punto-sobre).sqrMagnitude;
                    if(distancia2<distancia) {distancia=distancia2;mejor=sobre;}
                }
            return mejor;
        }
    }
}
