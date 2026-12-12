#if UNITY_EDITOR
using System.Collections;
using System.Linq;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    public sealed class ArchivoDeLiraTest : RecorridoConMandoTest
    {
        static string destino;
        protected override string OutputFolder => destino;
        protected override string Title => "Del cotejo hasta el patio con el recibo";
        public static void Run(string output){destino=output; Launch<ArchivoDeLiraTest>();}

        IEnumerator Abrir(InspectionPoint mesa)
        {
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked,6);
            Vector3 book=mesa.InteractionPoint;
            if(Flat(book-Motor.transform.position).magnitude>2f){
                yield return Travel(P(-40.22f,40.95f),.34f,null,false);
                yield return Travel(P(-41.02f,39.76f),.22f,null,false);
            }
            // En el escabel la altura de los peldaños cambia. Seguir su eje con el stick.
            foreach (Vector3 pies in new[]{P(-41.42f,39.14f),P(-41.77f,39.10f),P(-42.14f,39.12f)})
            {
                if(Same(Interactor.Current,mesa) && Interactor.CurrentAvailability==Availability.Ready)break;
                yield return Travel(pies,.12f,mesa,false);
                if(!Same(Interactor.Current,mesa))
                    yield return Hold(StickFor(Flat(book-Motor.transform.position)),.20f);
            }
            yield return Use(mesa);
            if(blocked) yield break;
            yield return WaitFor(()=>director.Reading && director.Reading.Settled,5);
            if(!director.Reading || !director.Reading.Settled)Stop("La lectura devolvió al suelo sin abrir el libro");
        }
        IEnumerator Cerrar()
        {
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe && !director.Reading,5);
        }
        IEnumerator IrAlFolio(int n)
        {
            while(!blocked && director.Reading.Spread!=n){
                int previo=director.Reading.Spread;
                yield return Press(previo<n ? GamepadButton.DpadRight : GamepadButton.DpadLeft);
                yield return WaitFor(()=>director.Reading.Settled && director.Reading.Spread!=previo,2);
                if(director.Reading.Spread==previo) Stop("No pasó al folio "+n);
            }
        }
        protected override IEnumerator Checks()
        {
            Bind();
            var mesa=Spot("valdara.biblioteca.copias") as InspectionPoint;
            if(!Check(mesa && GameState.Reached("valdara.biblioteca.copia_aislada"), "El gato conserva la copia de Lira y su posición en el archivo"))yield break;
            if(!GameState.Reached("biblioteca_cotejada")){
                yield return Abrir(mesa); if(blocked)yield break;
                for(int n=0;n<3;n++){
                    yield return IrAlFolio(n); if(blocked)yield break;
                    yield return Press(n==1 ? GamepadButton.DpadUp : GamepadButton.DpadDown);
                    yield return Press(GamepadButton.South);
                    if(!Check(GameState.Reached("biblioteca_cotejada/folio/"+n),"Se leyó la diferencia del folio "+(n+1)))yield break;
                }
                yield return Cerrar();
            }
            if(!GameState.Reached(ArchiveDrawer.Mission)){
                var lira=FindObjectsByType<Talker>().First(x=>x.DisplayName=="Lira"&&x.enabled);
                yield return Use(lira); if(blocked)yield break;
                yield return Lines();
                if(!Check(GameState.Reached(ArchiveDrawer.Mission),"Lira indica dónde se guardan los envíos"))yield break;
            }
            foreach(int n in new[]{0,1,2}){
                if(!GameState.Reached(ArchiveDrawer.Card(n)))yield return Use(Spot(ArchiveDrawer.Card(n)));
                if(blocked)yield break;
            }
            if(!GameState.Reached(ArchiveDrawer.Marked)){
                yield return Abrir(mesa);if(blocked)yield break;
                yield return IrAlFolio(ArchiveDrawer.Shelter);if(blocked)yield break;
                yield return Press(GamepadButton.South);
                yield return Cerrar();
                yield return Use(Spot(ArchiveDrawer.Card(ArchiveDrawer.Shelter)));if(blocked)yield break;
            }
            if(!GameState.Reached(ArchiveDrawer.Sealed))yield return Use(Spot("valdara.biblioteca.fijar"));
            if(blocked || !Check(Notebook.Entries.Any(e=>e.Evidence.Id=="envio_refugio"),"Se fijó el recibo del refugio"))yield break;
            var save=FindAnyObjectByType<SaveSystem>();
            save.RequestSave("El recibo del refugio en la biblioteca", string.Empty);
            yield return WaitFor(()=>!save.SavePending,5);
            if(save.HasSave && save.LastLabel=="El recibo del refugio en la biblioteca")
                System.IO.File.Copy(save.FilePath,System.IO.Path.Combine(OutputFolder,"recibo-en-la-biblioteca.json"),true);
            var salida=Spot("valdara.biblioteca.salida");
            yield return Route("Salir por el pasillo", salida.InteractionPoint+P(0,2.15f));
            yield return Use(salida);if(blocked)yield break;
            yield return WaitFor(()=>!Motor.IsLocked && Reader.IsGameplay && Motor.transform.position.y > -5,8);
            var escalera=Spot("valdara.biblioteca.entrada").transform;
            yield return Route("Bajar del árbol",escalera.TransformPoint(new Vector3(0,0,-2.75f)),escalera.TransformPoint(new Vector3(0,0,-5.45f)));
            yield return Route("Volver al molino por los puentes",P(-41.5f,33.2f),P(-37,31.4f),P(-33.2f,30.7f),P(-30,29),P(-26.4f,27.2f),P(-22.6f,26.4f),P(-18.2f,25.1f),P(-16.8f,25),P(-14.62f,25.69f),P(-16.5f,29.5f),P(-17.6f,35.8f),P(-17.6f,37.7f),P(-17.6f,40),P(-17.6f,43),P(-18,45.2f),P(-17,48));
            if(blocked)yield break;
            var mora=Npc("Mora_Placa");
            yield return Travel(mora.transform.position,.75f,mora,false);
            Check(Flat(Motor.transform.position-mora.transform.position).magnitude < 5f, "La misma partida alcanza a Mora antes de entregarle el recibo");
        }
    }
}
#endif
