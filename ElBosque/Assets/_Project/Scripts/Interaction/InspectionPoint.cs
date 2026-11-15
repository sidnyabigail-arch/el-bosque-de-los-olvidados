using ElBosque.Cameras;
using ElBosque.Core;
using UnityEngine;
using UnityEngine.Events;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Inspección en primera persona (INS, §11.6): punto donde se coloca el gato, cámara definida
    /// por el objeto, mirada limitada, texto legible en la interfaz y salida siempre disponible.
    /// La primera lectura completa dispara su evento una sola vez al salir (§11.11); cancelar
    /// antes de leer no consume nada.
    /// </summary>
    public class InspectionPoint : PersistentInteractable
    {
        [SerializeField] string label = "diario";
        [SerializeField] string title;
        [SerializeField, TextArea(3, 8)] string body;
        [SerializeField] CameraDirector director;

        [Header("Encuadre")]
        [Tooltip("Pies del gato durante la inspección; su eje Z es hacia dónde mira.")]
        [SerializeField] Transform actorPoint;
        [Tooltip("Posición y orientación de la cámara INS, dentro del espacio físico.")]
        [SerializeField] Transform cameraSocket;
        [Tooltip("Objeto observado: mantiene su tamaño durante la transición.")]
        [SerializeField] Transform subject;
        [SerializeField] float fieldOfView = 45f;
        [SerializeField] float yawLimit = 25f;
        [SerializeField] Vector2 pitchLimits = new Vector2(-15f, 20f);

        [Header("Lectura")]
        [Tooltip("Segundos de inspección que cuentan como lectura completa.")]
        [SerializeField] float readSeconds = 1.2f;
        [SerializeField] UnityEvent firstReadClosed = new UnityEvent();

        public string Title => title;
        public string Body => body;
        public Vector3 ActorPosition => actorPoint.position;
        public Vector3 ActorForward => actorPoint.forward;
        public float FieldOfView => fieldOfView;
        public float YawLimit => yawLimit;
        public Vector2 PitchLimits => pitchLimits;
        public bool WasRead => GameState.IsConsumed(PersistentId);
        public UnityEvent FirstReadClosed => firstReadClosed;
        public override string Prompt => $"Examinar {label}";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!director.CanInspect) return Availability.Hidden;
            if (interactor.Motor.IsSpaceFree(actorPoint.position)) return Availability.Ready;
            blockedReason = "Algo ocupa el sitio";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            director.RequestInspection(this);
            return null;
        }

        /// <summary>Encuadre INS con la mirada aplicada (grados respecto a la cámara definida).</summary>
        public CameraPose Pose(float yaw, float pitch)
        {
            Quaternion rotation = Quaternion.AngleAxis(yaw, Vector3.up) * cameraSocket.rotation * Quaternion.AngleAxis(pitch, Vector3.right);
            float distance = Vector3.Distance(cameraSocket.position, subject.position);
            return new CameraPose
            {
                Position = cameraSocket.position,
                Rotation = rotation,
                Focus = cameraSocket.position + rotation * Vector3.forward * distance,
                FieldOfView = fieldOfView,
            };
        }

        /// <summary>Lo llama el director al cerrar la inspección.</summary>
        public void NotifyClosed(float secondsInspected)
        {
            if (secondsInspected >= readSeconds && GameState.TryConsume(PersistentId)) firstReadClosed.Invoke();
        }
    }
}
