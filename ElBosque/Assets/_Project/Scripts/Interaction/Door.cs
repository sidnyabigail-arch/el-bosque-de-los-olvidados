using System.Collections;
using ElBosque.Audio;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Puerta que se abre y cierra. El punto de interacción es el centro del vano, que no gira.</summary>
    public class Door : PersistentInteractable
    {
        [SerializeField] Transform hinge;
        [Tooltip("Ángulo de la bisagra abierta; positivo abre hacia dentro.")]
        [SerializeField] float openAngle = 100f;
        [SerializeField] float swingSeconds = 0.35f;
        [Tooltip("Distancia mínima al vano para poder cerrar sin atrapar al gato.")]
        [SerializeField] float clearance = 0.45f;
        [Tooltip("Marca necesaria para abrirla; vacío = siempre se puede.")]
        [SerializeField] string requiredFlag;
        [SerializeField] string lockedReason = "Está atrancada";
        [System.Serializable]
        struct Condition
        {
            public string milestone;
            public string reason;
        }
        [SerializeField] Condition[] openingConditions;
        [Tooltip("Un paso interior ya resuelto también desbloquea la puerta en partidas anteriores.")]
        [SerializeField] string interiorProgress;
        bool HasConditions => openingConditions != null && openingConditions.Length > 0;
        string Passed => PersistentId + ".umbral_abierto";

        Coroutine swing;

        public bool IsOpen => GameState.HasFlag(PersistentId);
        public override string Prompt => IsOpen ? "Cerrar puerta" : "Abrir puerta";

        void Start()
        {
            hinge.localRotation = TargetRotation;
            if (HasConditions && IsOpen) GameState.TryConsume(Passed);
        }

        Quaternion TargetRotation => Quaternion.Euler(0f, IsOpen ? openAngle : 0f, 0f);

        /// <summary>Cierra y guarda la hoja antes del descanso; no modifica el acceso al despertar.</summary>
        public void CloseForRest()
        {
            bool wasOpen = IsOpen;
            if (swing != null) StopCoroutine(swing);
            swing = null;
            GameState.SetFlag(PersistentId, false);
            hinge.localRotation = TargetRotation;
            if (wasOpen) GameAudio.PlayAt(SoundKeys.DoorClose, hinge ? hinge.position : transform.position);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            bool knownDoor = HasConditions && (GameState.Reached(Passed) || GameState.Reached(interiorProgress) ||
                Vector3.Dot(interactor.transform.position - InteractionPoint, transform.forward) > .05f);
            if (!IsOpen && !knownDoor && !string.IsNullOrEmpty(requiredFlag) && !GameState.Reached(requiredFlag))
            {
                blockedReason = lockedReason;
                return Availability.Blocked;
            }
            if (!IsOpen && !knownDoor && HasConditions)
            {
                foreach (var condition in openingConditions)
                {
                    if (GameState.Reached(condition.milestone)) continue;
                    blockedReason = condition.reason;
                    return Availability.Blocked;
                }
            }
            float distance = Vector3.ProjectOnPlane(InteractionPoint - interactor.transform.position, Vector3.up).magnitude;
            if (IsOpen && distance < clearance)
            {
                blockedReason = "Apártate del vano";
                return Availability.Blocked;
            }
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (HasConditions && !IsOpen) GameState.TryConsume(Passed);
            GameState.SetFlag(PersistentId, !IsOpen);
            if (swing != null) StopCoroutine(swing);
            swing = StartCoroutine(Swing(TargetRotation));
            return null;
        }

        IEnumerator Swing(Quaternion target)
        {
            Quaternion from = hinge.localRotation;
            for (float t = 0f; t < 1f; t += Time.deltaTime / swingSeconds)
            {
                hinge.localRotation = Quaternion.Slerp(from, target, Mathf.SmoothStep(0f, 1f, t));
                yield return null;
            }
            hinge.localRotation = target;
            swing = null;
        }
    }
}
