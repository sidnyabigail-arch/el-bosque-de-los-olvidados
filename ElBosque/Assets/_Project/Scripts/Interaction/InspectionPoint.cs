using ElBosque.Cameras;
using ElBosque.Core;
using UnityEngine;
using UnityEngine.Events;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Inspección en primera persona (INS, §11.6): punto donde se coloca el gato, cámara que sale
    /// de sus ojos (con una inclinación opcional y acotada hacia el objeto), mirada limitada, texto
    /// legible en la interfaz y salida siempre disponible.
    /// La primera lectura completa dispara su evento una sola vez al salir (§11.11); cancelar
    /// antes de leer no consume nada.
    /// </summary>
    public class InspectionPoint : PersistentInteractable
    {
        const float MaxLean = 0.3f;
        // Al inclinarse la cabeza también baja, en proporción a lo que avanza.
        const float LeanDrop = 0.4f;
        // §14.1: la primera persona alcanza sus objetos desde la altura del gato.
        const float MaxReach = 1.2f;
        const float TypicalEyeHeight = 0.6f;

        [SerializeField] string label = "diario";
        [SerializeField] string title;
        [SerializeField, TextArea(3, 8)] string body;
        [SerializeField] CameraDirector director;
        [Tooltip("Solo se ofrece si esta marca de GameState está activa. Vacío = siempre.")]
        [SerializeField] string requiredFlag;
        [SerializeField] string hiddenFrom;

        [Header("Encuadre en primera persona")]
        [Tooltip("Pies del gato durante la inspección; su eje Z es hacia dónde mira.")]
        [SerializeField] Transform actorPoint;
        [Tooltip("El gato toma el libro desde el lado por el que se acercó, sin rodear el mueble.")]
        [SerializeField] bool readFromReach;
        [Tooltip("Objeto observado: la cámara lo mira desde los ojos del gato.")]
        [SerializeField] Transform subject;
        [Tooltip("Metros que el gato se inclina hacia el objeto (0 = desde su sitio).")]
        [SerializeField, Range(0f, MaxLean)] float lean;
        [SerializeField] float fieldOfView = 45f;
        [SerializeField] float yawLimit = 25f;
        [SerializeField] Vector2 pitchLimits = new Vector2(-15f, 20f);

        [Header("Lectura")]
        [Tooltip("Segundos de inspección que cuentan como lectura completa.")]
        [SerializeField] float readSeconds = 1.2f;
        [SerializeField] UnityEvent firstReadClosed = new UnityEvent();
        [Tooltip("Prueba que se anota en el cuaderno con la primera lectura completa.")]
        [SerializeField] EvidenceDefinition evidence;
        [SerializeField] string evidenceWhere;

        BookReading book;
        void Awake() => book = GetComponent<BookReading>();
        public string Title => title;
        public string Body => body;
        public Vector3 ActorPosition => actorPoint.position;
        public Vector3 ActorForward => actorPoint.forward;
        public bool ReadFromReach => readFromReach;
        public Vector3 SubjectPosition => subject.position;
        public float FieldOfView => fieldOfView;
        public float Lean => lean;
        public float YawLimit => yawLimit;
        public Vector2 PitchLimits => pitchLimits;
        public bool WasRead => GameState.IsConsumed(PersistentId);
        public UnityEvent FirstReadClosed => firstReadClosed;
        public override string Prompt => book && book.ShippingReady ? "Cotejar las fichas con la cinta" : $"Examinar {label}";

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!director.CanInspect || (!string.IsNullOrEmpty(hiddenFrom) && GameState.Reached(hiddenFrom))) return Availability.Hidden;
            if (!string.IsNullOrEmpty(requiredFlag) && !GameState.Reached(requiredFlag)) return Availability.Hidden;
            if (readFromReach || interactor.Motor.IsSpaceFree(actorPoint.position)) return Availability.Ready;
            blockedReason = "Algo ocupa el sitio";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            director.RequestInspection(this);
            return null;
        }

        /// <summary>Distancia total que se desplaza la cámara al inclinarse (avance y descenso).</summary>
        public float LeanDistance => lean * Mathf.Sqrt(1f + LeanDrop * LeanDrop);

        /// <summary>Posición de la cámara: los ojos reales del gato más la inclinación hacia el objeto.</summary>
        public Vector3 EyePosition(Vector3 eyes)
        {
            Vector3 toward = Vector3.ProjectOnPlane(subject.position - eyes, Vector3.up);
            if (toward.sqrMagnitude < 1e-4f) return eyes;
            return eyes + toward.normalized * lean + Vector3.down * (lean * LeanDrop);
        }

        /// <summary>Encuadre INS con la mirada aplicada (grados respecto a mirar el objeto).</summary>
        public CameraPose Pose(Vector3 eyes, float yaw, float pitch)
        {
            Vector3 position = EyePosition(eyes);
            Quaternion look = Quaternion.LookRotation(subject.position - position, Vector3.up);
            Quaternion rotation = Quaternion.AngleAxis(yaw, Vector3.up) * look * Quaternion.AngleAxis(pitch, Vector3.right);
            float distance = Vector3.Distance(position, subject.position);
            return new CameraPose
            {
                Position = position,
                Rotation = rotation,
                Focus = position + rotation * Vector3.forward * distance,
                FieldOfView = fieldOfView,
            };
        }

        void OnValidate()
        {
            if (actorPoint == null) return;
            // Se mide hasta lo que el gato toca (la cerradura), no hasta lo que ve a través de ella.
            float reach = Vector3.Distance(actorPoint.position + Vector3.up * TypicalEyeHeight, InteractionPoint);
            if (reach > MaxReach)
                Debug.LogWarning($"[El Bosque] «{label}» queda a {reach:0.00} m de los ojos del gato; acércalo (máximo {MaxReach} m, §14.1)", this);
        }

        /// <summary>Lo llama el director al cerrar la inspección.</summary>
        public void NotifyClosed(float secondsInspected)
        {
            if (secondsInspected >= readSeconds) RecordReading(evidenceWhere);
        }

        // Una ficha y su copia firmada documentan la misma prueba con procedencia visible en el cuaderno.
        internal void RecordReading(string where)
        {
            if (!GameState.TryConsume(PersistentId)) return;
            if (evidence != null) Notebook.Record(evidence, where);
            firstReadClosed.Invoke();
        }
    }
}
