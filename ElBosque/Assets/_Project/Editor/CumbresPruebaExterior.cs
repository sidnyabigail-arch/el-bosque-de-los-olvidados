using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Regiones.Cumbres;
using ElBosque.Resonance;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
using Mando = ElBosque.Regiones.Cumbres.CumbresPunto;

namespace ElBosque.EditorTools
{
    // Prueba temporal de contrato. Debe invocarse sólo en un Play desechable abierto por quien pide el turno.
    // No carga ni escribe archivos de partida; no llama a SaveSystem.Load, RequestSave, DeleteSave ni PlayerPrefs.Set...
    public static class CumbresPruebaExterior
    {
        public static string Comprobar(string reserva)
        {
            const string claveReserva="Cumbres.Exterior.PruebaReservada";
            if(!EditorApplication.isPlaying || string.IsNullOrEmpty(reserva) || SessionState.GetString(claveReserva,"")!=reserva)
                throw new InvalidOperationException("Falta la reserva explícita de este Play de prueba.");
            var escena=SceneManager.GetActiveScene();
            if(escena.path!="Assets/_Project/Scenes/CumbresEco.unity") throw new InvalidOperationException(escena.path);
            var saves=Object.FindObjectsByType<SaveSystem>().Single(x=>x.gameObject.scene==escena);
            if(!saves.FilePath.EndsWith("cumbres_eco.json",StringComparison.Ordinal)) throw new InvalidOperationException("Guardado no regional.");
            if(Enumerable.Range(0,3).Any(i=>GameState.HasFlag(CumbresRecorrido.ClaveCampana(i))) ||
                GameState.HasFlag(CumbresRecorrido.Atajo) || GameState.HasFlag(CumbresRecorrido.Puerta) || GameState.HasFlag(CumbresRecorrido.Raices))
                throw new InvalidOperationException("Esta prueba requiere un Play nuevo, sin progreso de C08.");
            var cuerpos=Object.FindObjectsByType<Mando>().Where(x=>x.gameObject.scene==escena).ToArray();
            var jugador=Object.FindObjectsByType<Interactor>().Single(x=>x.gameObject.scene==escena);
            var motor=jugador.GetComponent<CatMotor>();
            var pulso=jugador.GetComponent<ResonancePulse>();
            var fisicos=Object.FindObjectsByType<CumbresBarrera>().Where(x=>x.gameObject.scene==escena).ToArray();
            var salida=new StringBuilder();
            void Exige(bool vale,string texto) { if(!vale) throw new InvalidOperationException(texto); salida.AppendLine("OK "+texto); }
            Mando M(AccionCumbres a,int i=0) => cuerpos.Single(p=>p.Accion==a && p.Indice==i);
            bool Marcada(int i) => GameState.HasFlag(CumbresRecorrido.ClaveCampana(i));
            void Junto(Mando p,float suelo)
            {
                Vector3 pie=p.InteractionPoint; pie.y=suelo+.035f; pie-=Vector3.forward*.35f;
                motor.Teleport(pie,Quaternion.identity); Physics.SyncTransforms();
            }
            void Lee(AccionCumbres accion,int i=0) => M(accion,i).Interact(jugador);
            int escritos=saves.SavesWritten;
            foreach (var id in new[]{"rastrillo","cadenas","discos","atajo","gruta","torre"})
            {
                var b=fisicos.Single(r=>r.Id==id);
                Exige(b.Obstaculos.Length>0 && b.Obstaculos.All(c=>c && c.enabled && !c.isTrigger),"Barrera física registrada: "+id);
            }
            Lee(AccionCumbres.Atril,2); Lee(AccionCumbres.Atril,1);
            Exige(!Marcada(2)&&!Marcada(1),"Medio y alto no se aprenden fuera de orden");
            var firmar=M(AccionCumbres.Firma);
            Junto(firmar,3.98f); firmar.Resonate(pulso);
            Exige(!GameState.HasFlag(CumbresRecorrido.Puerta),"La campanilla sola no abre el oficio");
            var palanca=M(AccionCumbres.Palanca);
            Junto(palanca,1.75f); palanca.Interact(jugador);
            Exige(!GameState.HasFlag(CumbresRecorrido.Atajo),"La palanca alta no se activa desde la cota del puente bajo");
            M(AccionCumbres.Candado).Interact(jugador);
            Exige(!GameState.HasFlag(CumbresRecorrido.Atajo),"El candado inferior no libera la reja");
            for(int i=0;i<3;i++)
            {
                var atril=M(AccionCumbres.Atril,i);
                Junto(atril,new[]{1.10f,3.10f,4.80f}[i]); atril.Interact(jugador); atril.Interact(jugador);
                Exige(Marcada(i) && (i==2 || !Marcada(i+1)),"Un atril libera sólo su propio cierre: "+(i+1));
                string lugar=new[]{"Campanario bajo","Campanario medio","Campanario alto"}[i];
                Exige(Notebook.Places.Count(x=>x.Name==lugar)==1 && Notebook.Places.Any(x=>x.Name==lugar&&x.Note.Contains("Tablilla")),
                    "La reconsulta conserva una sola inscripción en "+lugar);
            }
            Junto(palanca,3.98f); palanca.Interact(jugador);
            Exige(GameState.HasFlag(CumbresRecorrido.Atajo),"La meseta sí libera el retorno");
            var poste=M(AccionCumbres.Anilla); Junto(poste,1.75f); poste.Resonate(pulso);
            Exige(GameState.HasFlag(CumbresRecorrido.Raices),"El soporte recoge las raíces de la escalera");
            Junto(firmar,3.98f); firmar.Resonate(pulso);
            Exige(!GameState.HasFlag(CumbresRecorrido.Puerta),"Los tres testimonios sin orientar los discos no abren");
            for(int i=0;i<3;i++) {var disco=M(AccionCumbres.Disco,i);Junto(disco,3.98f);disco.Interact(jugador);}
            Exige(!GameState.HasFlag(CumbresRecorrido.Puerta),"Alinear los discos sin firma mantiene la hoja cerrada");
            Junto(firmar,3.98f);
            var ajena=new GameObject("Campanilla externa de prueba"); ajena.SetActive(false);
            try {firmar.Resonate(ajena.AddComponent<ResonancePulse>());}
            finally {Object.Destroy(ajena);}
            Exige(!GameState.HasFlag(CumbresRecorrido.Puerta),"Un emisor ajeno a la campanilla del gato no firma");
            firmar.Resonate(pulso);
            Exige(GameState.HasFlag(CumbresRecorrido.Puerta),"La campanilla original sí reconoce los tres signos");
            Lee(AccionCumbres.Gruta);
            Exige(fisicos.Single(r=>r.Id=="gruta").Obstaculos.All(c=>c.enabled),"La ruta exterior sigue sellada al completar C08.02");

            var falsos=Object.FindObjectsByType<CumbresTablon>().Where(t=>t.gameObject.scene==escena).ToArray();
            Exige(falsos.Length==2 && falsos.All(t=>t.GetComponentsInChildren<Collider>().All(c=>!c.enabled)),
                "Sólo dos tablones espectrales y ninguno sostiene al gato");
            motor.Teleport(falsos[0].transform.position+Vector3.up*.03f,Quaternion.identity);
            falsos[0].Resonate(pulso);
            Exige(Notebook.Places.Any(p=>p.Name=="Cornisa de los ecos"),"El pulso registra los tablones sin apoyo");
            var consumidos=new List<string>();var flags=new List<string>();var keys=new List<string>();var values=new List<float>();
            GameState.Export(consumidos,flags,keys,values);
            var evidencias=new List<string>();var origenes=new List<string>();var lugares=new List<string>();var notas=new List<string>();
            Notebook.Export(evidencias,origenes,lugares,notas);
            Exige(flags.Contains(CumbresRecorrido.Atajo) && flags.Contains(CumbresRecorrido.Puerta) &&
                Enumerable.Range(0,3).All(i=>flags.Contains(CumbresRecorrido.ClaveCampana(i)))&&keys.Count(x=>x.StartsWith("cumbres.c08.disco_"))==3,
                "GameState.Export incluye puertas, atajo y cada disco");
            Exige(lugares.Count(x=>x.StartsWith("Campanario "))==3 && notas.Count(x=>x.Contains("Tablilla:"))==3,
                "Notebook.Export conserva las tres partituras");
            var pruebas=Notebook.Entries.ToDictionary(e=>e.Evidence.Id,e=>e.Evidence);
            string objetivo=Notebook.Objective;
            GameState.Import(consumidos,flags,keys,values);
            Notebook.Import(evidencias,origenes,objetivo,lugares,notas,id=>pruebas.TryGetValue(id,out var prueba)?prueba:null);
            var secuencia=Object.FindObjectsByType<CumbresRecorrido>().Single(r=>r.gameObject.scene==escena);
            Exige(Enumerable.Range(0,3).All(Marcada) && GameState.HasFlag(CumbresRecorrido.Atajo) &&
                GameState.HasFlag(CumbresRecorrido.Puerta) && secuencia.CombinacionCorrecta &&
                Notebook.Places.Count(p=>p.Name.StartsWith("Campanario "))==3 && Notebook.Objective==objetivo,
                "GameState.Import y Notebook.Import reconstruyen en memoria los signos, diales, atajo y umbral");
            Exige(escritos==saves.SavesWritten,"Ninguna acción de esta prueba escribió un archivo de guardado");
            return salida.ToString();
        }
    }
}
