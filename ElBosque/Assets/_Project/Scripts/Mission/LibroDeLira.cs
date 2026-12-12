using System.Collections;
using System.Linq;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class LibroDeLira : HistoriasDelArchivo
    {
        protected override string Prefijo => "lira.libro.";
        protected override string Pagina => "El libro que empezó otra historia";
        const string Indice="Índice de expedición de Vela";
        Transform mesa, claroLectura, cuaderno, atril, firmaLocal, firmaViaje, objetosArchivo, pliegoArchivo;
        const string FinalAntiguo="Cerré la puerta. Guardé la llave. Aquí acaba mi historia.";
        const string FinalNuevo="Hoy abrí la puerta. He oído pasos al otro lado. Quiero saber quién viene.";
        Transform LibroAbierto(Transform soporte,Vector3 punto,float escala)
        {
            var libro=Grupo(soporte,"Los dos finales de Vela",punto);
            libro.localScale=Vector3.one*escala;
            libro.gameObject.AddComponent<MeshFilter>().sharedMesh=Resources.Load<Mesh>("LibroDeVela/Encuadernacion");
            libro.gameObject.AddComponent<MeshRenderer>().sharedMaterial=Resources.Load<Material>("LibroDeVela/TintaSobrePergamino");
            return libro;
        }
        void LateUpdate()
        {
            if(objetosArchivo && objetosArchivo.gameObject.activeSelf!=Accesible)
                objetosArchivo.gameObject.SetActive(Accesible);
        }
        bool Elegido => Tiene("quedarse") || Tiene("viajar");
        protected override void Montar(bool archivo)
        {
            if(archivo)
            {
                objetosArchivo=Grupo(mundo,"Documentos de la encuadernadora",Vector3.zero);
                objetosArchivo.gameObject.SetActive(Accesible);
                var libro=Grupo(objetosArchivo,"Libro de los dos finales",new Vector3(4.54f,2.4f,-7.75f));
                var bandeja=Grupo(libro,"Bandeja de lectura en el canto delantero",new Vector3(.14f,.78f,-.56f));
                Pieza(bandeja,"Tabla de escritura",Vector3.zero,new Vector3(.7f,.055f,.46f),madera);
                foreach(float x in new[]{-.23f,.23f})
                    Pieza(bandeja,"Listón fijado bajo el tablero",new Vector3(x,-.07f,.22f),new Vector3(.065f,.09f,.61f),madera);
                pliegoArchivo=LibroAbierto(bandeja,Vector3.up*.03f,1f);
                Puesto(libro,"margen","Leer el nuevo final en los márgenes",new Vector3(.14f,.85f,-.63f));
                Puesto(libro,"respuesta","Leer la respuesta que acaba de aparecer",new Vector3(.14f,.85f,-.63f));
                var atrilCopia=Grupo(objetosArchivo,"Prensa para calcos",new Vector3(4.4f,2.4f,-9.12f));
                Pieza(atrilCopia,"Prensa de dos hojas",Vector3.up*.36f,new Vector3(.64f,.72f,.41f),madera);
                Pieza(atrilCopia,"Dos pliegos",Vector3.up*.735f,new Vector3(.58f,.023f,.35f),claro);
                Puesto(atrilCopia,"original","Prensar ambos finales con la huella de tu pata",Vector3.up*.73f,.85f);
                Puesto(mundo,"procedencia","Copiar la declaración de la encuadernadora",new Vector3(5.45f,2.01f,10.01f));
                return;
            }
            mesa=mundo.Find("Aldea/Biblioteca de Lira/Sala de lectura/Mesa de cotejo");
            if(!mesa)return;
            claroLectura=Grupo(mundo,"Parada de la biblioteca viajera",mundo.InverseTransformPoint(new Vector3(-46.4f,0,34.2f)));
            atril=Grupo(mesa,"Habitación de Vela",new Vector3(.68f,.81f,.09f));
            Pieza(atril,"Atril de madera",Vector3.zero,new Vector3(.45f,.075f,.3f),madera);
            LibroAbierto(atril,Vector3.up*.041f,.70f);
            cuaderno=Grupo(claroLectura,"Cartera de Vela",Vector3.zero);
            Pieza(cuaderno,"Pupitre de la biblioteca",Vector3.up*.39f,new Vector3(.83f,.78f,.47f),madera);
            LibroAbierto(cuaderno,Vector3.up*.786f,.95f);
            firmaLocal=Firma(atril,.086f);
            firmaViaje=Firma(cuaderno,.848f);
            Puesto(mesa,"consulta","Mostrar a Lira las dos versiones",new Vector3(.61f,.84f,-.36f));
            Puesto(mesa,"soporte","Coser un pliego sin nombre al lomo",new Vector3(-.74f,.82f,-.31f),.9f);
            Puesto(mesa,"quedarse","Ofrecerle una habitación junto al atril",new Vector3(.67f,.83f,-.28f));
            Puesto(claroLectura,"viajar","Invitarla a probar la biblioteca viajera",new Vector3(0,.67f,0));
            Puesto(mesa,"nombre","Registrar con Lira el nombre elegido",new Vector3(-.56f,.83f,-.33f));
            Puesto(mesa,"servicio","Consultar a Vela el índice de pistas",new Vector3(.66f,.87f,-.21f));
            Puesto(claroLectura,"cartera","Consultar a Vela la cartera de expedición",Vector3.up*.84f);
        }
        Transform Firma(Transform padre,float altura)
        {
            var nombre=Grupo(padre,"La firma nueva de Vela",new Vector3(-.09f,altura,-.035f));
            // V dibujada con dos trazos sobre la hoja; la última letra termina en un subrayado.
            var iz=Pieza(nombre,"Primer trazo",new Vector3(0,0,.005f),new Vector3(.009f,.005f,.049f),metal,-23);
            Pieza(nombre,"Segundo trazo",new Vector3(.017f,0,.005f),iz.localScale,metal,23);
            Pieza(nombre,"Rúbrica",new Vector3(.066f,0,.022f),new Vector3(.095f,.005f,.008f),metal,9);
            return nombre;
        }
        IEnumerator Firmar(Transform firma)
        {
            if(!firma||GameSettings.ReducedMotion)yield break;
            for(float t=0;t<1;t+=Time.deltaTime/1.2f)
            {
                firma.localScale=new Vector3(Mathf.Max(.01f,Mathf.SmoothStep(0,1,t)),1,1);
                yield return null;
            }
            firma.localScale=Vector3.one;
        }
        protected override void Refrescar()
        {
            if(atril)atril.gameObject.SetActive(Tiene("soporte")&&!Tiene("viajar"));
            if(firmaLocal)firmaLocal.gameObject.SetActive(Tiene("quedarse"));
            if(firmaViaje)firmaViaje.gameObject.SetActive(Tiene("viajar"));
            if(cuaderno)cuaderno.gameObject.SetActive(Tiene("soporte")&&!Tiene("quedarse"));
        }
        protected override bool Disponible(string id) => id switch {
            "margen"=>!Tiene(id),"original"=>Tiene("margen")&&!Tiene(id),"respuesta"=>Tiene("original")&&!Tiene(id),
            "procedencia"=>Tiene("respuesta")&&!Tiene(id),"consulta"=>Tiene("procedencia")&&!Tiene(id),
            "soporte"=>Tiene("consulta")&&!Tiene(id),"quedarse" or "viajar"=>Tiene("soporte")&&!Elegido,
            "nombre"=>Elegido&&!Tiene(id),"servicio"=>Tiene("nombre")&&Tiene("quedarse"),"cartera"=>Tiene("nombre")&&Tiene("viajar"),_=>false};
        static string Listado()=>string.Join("\n",Notebook.Entries.Where(e=>e.Evidence).Select(e=>e.Evidence.Title+" · "+e.Where));
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void SeguirExpediciones()
        {
            Notebook.EntryAdded-=Anotar;
            Notebook.EntryAdded+=Anotar;
        }
        static void Anotar(Notebook.Entry prueba)
        {
            if(GameState.Reached("lira.libro.nombre"))Notebook.NotePlace(Indice,Listado());
        }
        protected override void Usar(string id)
        {
            switch(id)
            {
                case "margen":Hablar("Los dos finales","En el texto antiguo: «"+FinalAntiguo+"» En el margen: «"+FinalNuevo+"» ¿Guardarías ambos antes de volver la hoja?",()=>{Marcar(id,"Busca la prensa al lado de la mesa de pergaminos y calca las dos versiones.");
                        GardenFountainLoop.ShowLandmark(gameObject,gato,Prefijo+"dos_finales_abiertos",pliegoArchivo,
                            new Vector3(0,.78f,-.22f),new Vector3(0,.035f,0),"Dos finales. Ahora puedo guardar los dos.");},true);break;
                case "original":Notebook.NotePlace("Los dos finales preservados","Versión antigua: «"+FinalAntiguo+"» Margen posterior: «"+FinalNuevo+"»");Marcar(id,"Guardaste ambos finales. Una mancha de tinta de tu pata quedó en el calco. Vuelve al libro.");break;
                case "respuesta":Hablar("En el margen","Dejaste una patita negra en la prensa. La mía sigue limpia. ¿Cómo se siente mancharse?",()=>Marcar(id,"La respuesta recuerda el calco que acabas de hacer. Busca en la mesa de registros el testimonio de la encuadernadora."));break;
                case "procedencia":Marcar(id,"La encuadernadora firmó la cubierta, nunca el nombre de quien escribe dentro. Lleva el testimonio y ambas versiones a Lira.");break;
                case "consulta":Hablar("Lira","Iba a sellar el primer final. Pero alguien ha respondido al calco. Guardaré ambos; cosemos un pliego donde pueda escribir por sí misma.",()=>Marcar(id,"En la mesa de cotejo hay un pliego sin nombre. Cóselo al lomo."));break;
                case "soporte":Marcar(id,"Ofrécele un lugar junto al atril o acompáñala al claro de lectura donde parte la biblioteca viajera.");break;
                case "quedarse":case "viajar":
                    bool viaje=id=="viajar";Hablar("En el margen",viaje?"Sí, quiero viajar. Me gusta que cada lector llegue con polvo de otro camino. Quiero llamarme Vela.":"Sí, quiero quedarme. Aquí oigo la lluvia en el mismo cristal y nunca suena igual. Quiero llamarme Vela.",()=>{Marcar(id,"Vela eligió "+(viaje?"viajar con la biblioteca.":"su habitación en la biblioteca.")+" Regresa a la mesa de Lira para firmar.");StartCoroutine(Firmar(viaje?firmaViaje:firmaLocal));Plano(id,viaje?firmaViaje:firmaLocal,"Una letra nueva ocupa el espacio reservado al nombre: Vela.");});break;
                case "nombre":Hablar("Lira","Vela. Debajo anoto quién encuadernó el primer libro y dejo la siguiente línea para ti.",()=>{Notebook.NotePlace(Indice,Listado());Marcar(id,"Vela conserva tus anotaciones de expedición y el lugar donde encontraste cada pista.");});break;
                case "servicio":case "cartera":Notebook.NotePlace(Indice,Listado());Hablar("Vela",Notebook.Entries.Count>0?"La última pista de tu índice: "+Notebook.Entries.Last().Evidence.Title+" · "+Notebook.Entries.Last().Where+". Copié las demás en tu cuaderno.":"He preparado el índice. Copiaré cada pista junto a su procedencia.",()=>{});break;
            }
        }
    }
}
