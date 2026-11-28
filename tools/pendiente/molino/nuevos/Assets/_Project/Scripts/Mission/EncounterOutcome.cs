using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Lo que deja un encuentro al ganarlo (C03.01): una marca de GameState (la raíz del umbral suelta la puerta del
    /// molino) y un aviso. Si la partida ya pasó de ese punto antes de existir el encuentro (<see cref="skipIfReached"/>),
    /// se da por ganado antes de que arranque, para no pelear en un patio que ya era seguro.
    /// </summary>
    // Antes que EncounterController, que mira en su Awake si ya está ganado.
    [DefaultExecutionOrder(-20)]
    public class EncounterOutcome : MonoBehaviour
    {
        [SerializeField] EncounterController encounter;
        [SerializeField] string setFlag;
        [SerializeField] string message;
        [Tooltip("Hito posterior: si ya se alcanzó, el encuentro se da por ganado al cargar. Vacío = nunca.")]
        [SerializeField] string skipIfReached;

        void Awake()
        {
            string id = encounter.PersistentId;
            if (!string.IsNullOrEmpty(skipIfReached) && GameState.Reached(skipIfReached)) GameState.TryConsume(id);
            if (GameState.IsConsumed(id) && !string.IsNullOrEmpty(setFlag)) GameState.SetFlag(setFlag);
            encounter.Completed += OnCompleted;
        }

        void OnDestroy()
        {
            if (encounter != null) encounter.Completed -= OnCompleted;
        }

        void OnCompleted()
        {
            if (!string.IsNullOrEmpty(setFlag)) GameState.SetFlag(setFlag);
            if (!string.IsNullOrEmpty(message)) Messages.Show(message);
        }
    }
}
