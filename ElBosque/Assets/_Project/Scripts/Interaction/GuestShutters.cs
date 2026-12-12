using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Primero se ajusta el cierre. A partir de entonces el gato puede abrir y cerrar los postigos.</summary>
    public class GuestShutters : PersistentInteractable
    {
        [SerializeField] Transform left, right;
        float angle, target;
        // E01 ajusta el mismo cierre. Si nunca se usaron los postigos, siguen abiertos.
        bool repaired => GameState.Reached(PersistentId) || GameState.Reached(HeartJourney.Hinge);
        bool closed => repaired && GameState.GetValue(PersistentId, GameState.Reached(PersistentId) ? 1f : 0f) > .5f;
        public override string Prompt => !repaired ? "Arreglar el cierre de la ventana" : closed ? "Abrir los postigos" : "Cerrar los postigos";
        public override float HoldSeconds => repaired ? 0f : .65f;

        void Start()
        {
            target = closed ? 0f : 142f;
            Pose(target);
        }

        void Update()
        {
            if (angle != target) Pose(Mathf.MoveTowards(angle, target, 290f * Time.deltaTime));
        }

        void Pose(float open)
        {
            angle = open;
            left.localRotation = Quaternion.Euler(0, angle, 0);
            right.localRotation = Quaternion.Euler(0, -angle, 0);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!repaired && GameState.Reached(HeartJourney.Restored)) return Availability.Hidden;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            bool fixing = !repaired;
            bool closing = fixing || !closed;
            if (fixing) GameState.TryConsume(PersistentId);
            GameState.SetValue(PersistentId, closing ? 1f : 0f);
            target = closing ? 0f : 142f;
            GameAudio.PlayAt(fixing ? SoundKeys.Repair : closing ? SoundKeys.DoorClose : SoundKeys.DoorOpen, transform.position, 0, .47f);
            return null;
        }
    }
}
