using System.Collections;
using ElBosque.Dialogue;
using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;
using Step = ElBosque.Mission.TimoMachineQuest.Step;

namespace ElBosque.Interaction
{
    public sealed class TimoConversacionMaquina : Interactable
    {
        DialogueRunner runner;
        PuebloVivoTimoAparato aparato;
        Step Current => TimoMachineQuest.Can(Step.Study) ? Step.Study : Step.Finish;
        public override string Prompt => TimoMachineQuest.Prompt(Current);
        public override Vector3 InteractionPoint => transform.position + Vector3.up * .55f;

        internal void Configure(DialogueRunner dialogue, PuebloVivoTimoAparato source)
        {
            runner = dialogue;
            aparato = source;
            SetRuntimePriority(8);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return runner && !runner.IsRunning && !Cutscene.AnyPlaying && TimoMachineQuest.Can(Current)
                ? Availability.Ready : Availability.Hidden;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) == Availability.Ready)
                StartCoroutine(Hablar(Current));
            return null;
        }

        IEnumerator Hablar(Step step)
        {
            var texto = ScriptableObject.CreateInstance<DialogueAsset>();
            var nodo = new DialogueNode { id = "timo_maquina" };
            bool antigua = TimoMachineQuest.Postgame;
            if (step == Step.Study)
            {
                nodo.lines.Add(new DialogueLine { text = "El eje, la puerta y la orden… Sí. Son las tres señales de la misma grabación.",
                    gesture = "Senalar", aimGesture = true, gestureTarget = aparato.InteractionPoint });
                nodo.lines.Add(new DialogueLine { text = antigua
                    ? "Esta bobina guarda una simulación vieja. Mira el eje de mi vehículo. Tiene la misma grieta. Hay que arreglarlo y aislar el simulador antes de sacar el carro."
                    : GameState.Reached(HeartJourney.Restored) ? "El archivo preparaba esa versión antes del pacto. La grieta sigue ahí. Arreglemos el eje y desconectemos la raíz del taller."
                    : "El archivo prepara esa versión del taller. Todavía podemos impedir el accidente. Hay que reparar el eje y desconectar la raíz que daría la orden." });
            }
            else
            {
                nodo.lines.Add(new DialogueLine { text = antigua
                    ? "¿Has visto la rueda al pasar el umbral? Ni un temblor. Con estos avisos podré mantener abiertas las rutas."
                    : "La puerta sigue en su sitio. Ahora el aparato avisa de alteraciones y reparte el mantenimiento entre los puestos." });
                nodo.lines.Add(new DialogueLine { text = "Dejé un gancho de repuesto junto a la pasarela del molino. Llévate la lámpara al Pantano: alumbra más lejos y avisa antes de una descarga." });
                nodo.lines.Add(new DialogueLine { text = "¿Y qué quiero construir cuando ya no tenga que prevenir correcciones? Algo que nos lleve lejos. ¿Me alcanzas ese mapa?" });
            }
            texto.Nodes.Add(nodo);
            runner.Begin(texto, "Timo");
            while (runner.IsRunning) yield return null;
            TimoMachineQuest.TryAct(step);
            Destroy(texto);
        }
    }
}
