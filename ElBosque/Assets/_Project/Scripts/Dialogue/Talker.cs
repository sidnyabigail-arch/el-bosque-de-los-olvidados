using ElBosque.Interaction;
using UnityEngine;

namespace ElBosque.Dialogue
{
    /// <summary>Personaje con el que se puede hablar. Se gira hacia el gato al empezar.</summary>
    public class Talker : Interactable
    {
        [SerializeField] string displayName = "Mora";
        [SerializeField] DialogueAsset dialogue;
        [SerializeField] DialogueRunner runner;

        public string DisplayName => displayName;
        public override string Prompt => $"Hablar con {displayName}";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return runner.IsRunning ? Availability.Hidden : Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            Vector3 toCat = Vector3.ProjectOnPlane(interactor.transform.position - transform.position, Vector3.up);
            if (toCat.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(toCat, Vector3.up);
            interactor.Motor.FaceTowards(-toCat);
            runner.Begin(dialogue, displayName);
            return null;
        }
    }
}
