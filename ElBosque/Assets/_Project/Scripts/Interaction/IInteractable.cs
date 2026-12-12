using UnityEngine;

namespace ElBosque.Interaction
{
    public enum Availability
    {
        /// <summary>No se ofrece (ya usado, lado equivocado...).</summary>
        Hidden,
        /// <summary>Se muestra pero no se puede usar todavía; el indicador explica por qué.</summary>
        Blocked,
        Ready,
    }

    /// <summary>Una acción separada del cuerpo visible puede compartir su línea de visión.</summary>
    public interface IInteractionBody
    {
        bool OwnsCollider(Collider hit);
    }

    /// <summary>Contrato de un objeto con el que el gato puede interactuar (§10.4–10.5).</summary>
    public interface IInteractable
    {
        /// <summary>Verbo y objeto que muestra el indicador: «Subir al borde», «Hablar con Mora».</summary>
        string Prompt { get; }

        /// <summary>Desempata entre objetivos válidos; nunca vuelve válido uno fuera de alcance.</summary>
        int Priority { get; }

        /// <summary>Punto que se usa para medir alcance, orientación y línea de visión.</summary>
        Vector3 InteractionPoint { get; }

        /// <summary>0 = basta una pulsación; mayor que 0 = segundos que hay que mantener (reparar).</summary>
        float HoldSeconds { get; }

        Availability GetAvailability(Interactor interactor, out string blockedReason);

        /// <summary>
        /// Ejecuta la interacción. Devuelve una sesión si la acción continúa mientras se mantiene
        /// el botón (empujar por carril), o null si terminó en el acto.
        /// </summary>
        IInteractionSession Interact(Interactor interactor);
    }

    /// <summary>Acción en curso que pertenece a un objetivo hasta terminar o cancelarse (§10.4).</summary>
    public interface IInteractionSession
    {
        /// <summary>Avanza un fotograma. Devuelve false cuando la acción termina sola (tope del carril).</summary>
        bool Tick(Interactor interactor, float deltaTime);

        /// <summary>Se llama siempre al terminar: soltar, tope, cambio de contexto o desactivación.</summary>
        void End(Interactor interactor);
    }
}
