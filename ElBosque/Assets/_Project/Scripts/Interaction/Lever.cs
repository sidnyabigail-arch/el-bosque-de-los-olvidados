using System.Collections;
using ElBosque.Core;
using UnityEngine;
using UnityEngine.Events;

namespace ElBosque.Interaction
{
    /// <summary>Mecanismo de un solo uso (palanca del molino, S08). Su estado se guarda en GameState.</summary>
    public class Lever : PersistentInteractable
    {
        [SerializeField] string label = "palanca";
        [SerializeField] Transform handle;
        [SerializeField] Vector3 offEuler = new Vector3(-35f, 0f, 0f);
        [SerializeField] Vector3 onEuler = new Vector3(35f, 0f, 0f);
        [SerializeField] float throwSeconds = 0.3f;
        [SerializeField] UnityEvent activated = new UnityEvent();

        public UnityEvent Activated => activated;
        public bool IsOn => GameState.HasFlag(PersistentId);
        public override string Prompt => $"Accionar {label}";

        void Start()
        {
            handle.localRotation = Quaternion.Euler(IsOn ? onEuler : offEuler);
            if (IsOn) activated.Invoke();
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            return IsOn ? Availability.Hidden : Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (IsOn) return null;
            GameState.SetFlag(PersistentId);
            StartCoroutine(Throw());
            activated.Invoke();
            return null;
        }

        IEnumerator Throw()
        {
            Quaternion from = Quaternion.Euler(offEuler);
            Quaternion to = Quaternion.Euler(onEuler);
            for (float t = 0f; t < 1f; t += Time.deltaTime / throwSeconds)
            {
                handle.localRotation = Quaternion.Slerp(from, to, Mathf.SmoothStep(0f, 1f, t));
                yield return null;
            }
            handle.localRotation = to;
        }
    }
}
