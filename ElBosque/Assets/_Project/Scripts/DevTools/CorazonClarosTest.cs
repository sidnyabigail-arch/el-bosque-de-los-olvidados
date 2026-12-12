#if UNITY_EDITOR && BOSQUE_PRUEBAS_PLAZA
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    public sealed class CorazonClarosTest : RecorridoConMandoTest
    {
        static string output;
        protected override string Title=>"Claros del Corazón Blanco";
        protected override string OutputFolder=>output;
        public static void Run(string salida)
        {
            output=salida;
            Directory.CreateDirectory(output);
            Launch<CorazonClarosTest>();
        }
        protected override IEnumerator Checks()
        {
            Bind();
            var journey=FindAnyObjectByType<HeartJourney>();
            if(!Check(SceneManager.GetActiveScene().name=="CorazonBlanco" && PlazaTestRoutes.AwayFromPlaza &&
                journey && journey.Clearings.Length==2 && GameState.Reached(HeartJourney.Departure) &&
                !GameState.Reached(HeartJourney.Clearing(0)) && !GameState.Reached(HeartJourney.Clearing(1)),
                "La partida del arco norte llega al pie del árbol con los dos claros pendientes"))yield break;
            yield return Route("Desde la señal de llegada hasta la primera grada",P(.2f,-65f),P(1f,-61f),P(2.8f,-58f));
            if(blocked)yield break;
            yield return Aid(0);if(blocked)yield break;
            yield return Route("Subir hasta el relevo de las dos vigías",P(2,-51),P(.2f,-47),P(-1.2f,-44.8f),P(-3,-40));
            yield return Aid(1);if(blocked)yield break;
            yield return Route("Regresar al surco del primer claro",P(-1.2f,-44.8f),P(.2f,-47),P(2,-51));
            journey=FindAnyObjectByType<HeartJourney>();
            var clearing=journey.Clearings[0];
            Vector3 marks=Spot("corazon.final.defences.0").transform.position;
            yield return Travel(marks,.38f);if(blocked)yield break;
            yield return Wait(.95f);
            if(!Check(clearing.ShowingTracks && !GameState.HasFlag(HeartJourney.Warning(0)),
                "Acercarse a pie revela las grietas, antes de distinguir el terreno firme"))yield break;
            Vector3 axis=Vector3.ProjectOnPlane(marks-clearing.Conductor.transform.position,Vector3.up).normalized;
            Vector3 side=Vector3.Cross(Vector3.up,axis);
            yield return Travel(marks+side*2.25f,.24f);if(blocked)yield break;
            Check(GameState.HasFlag(HeartJourney.Warning(0)),"El desplazamiento lateral registra el alcance de la raíz sin pulsar acción");
            yield return Use(Spot("corazon.final.encounter.0"));if(blocked)yield break;
            Check(journey.Clearings[0].Active && !GameState.Reached(HeartJourney.Clearing(1)),"Comienza el primer encuentro y el segundo claro sigue pendiente");
        }
        IEnumerator Aid(int i)
        {
            var door=Spot("corazon.final.refuge."+i);
            yield return Use(door);if(blocked)yield break;
            var aid=FindAnyObjectByType<HeartJourney>().Clearings[i].RefugeAid;
            if(!Check(aid.Requested && !aid.Secured,"La conversación abre una petición y deja pendiente la ayuda"))yield break;
            yield return Use(aid,completeHold:true);if(blocked)yield break;
            if(!Check(aid.Supplied && !aid.Secured,"La tarea del terreno precede a la respuesta de sus habitantes"))yield break;
            if(i==0)
            {
                yield return Reload("Farol de la familia en camino");if(blocked)yield break;
                aid=FindAnyObjectByType<HeartJourney>().Clearings[i].RefugeAid;
                if(!Check(aid.Supplied && !aid.Secured && Motor.GetComponentsInChildren<Transform>().Any(t=>t.name=="Farol de la familia"),"La familia sigue esperando y el gato conserva el farol tras cargar"))yield break;
                yield return Use(Spot("corazon.final.refuge.0"));
            }
            else
            {
                yield return Press(GamepadButton.North);
                yield return WaitFor(()=>aid.Secured,2f);
            }
            Check(aid.Secured && Notebook.Places.Any(p=>p.Name=="Refugio del claro "+(i+1)),i==0?"La familia recibe su farol":"Las dos vigías responden a la campanilla");
        }
    }
}
#endif
