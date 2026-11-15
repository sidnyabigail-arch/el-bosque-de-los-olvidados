using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.Events;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Tres símbolos que se ordenan según el diagrama del diario (§9.7, paso 10). Solo se pueden
    /// girar con el soporte reparado; equivocarse no penaliza y el orden correcto se comprueba solo.
    /// </summary>
    public class SymbolLock : MonoBehaviour
    {
        [SerializeField] string persistentId;
        [SerializeField] SymbolDial[] dials;
        [Tooltip("Índice correcto de cada rueda, en el mismo orden.")]
        [SerializeField] int[] solution;
        [Tooltip("Tareas previas: soporte reparado, placa colocada…")]
        [SerializeField] RepairSpot[] requires;
        [SerializeField] string solvedMessage = "Los símbolos encajan";
        [SerializeField] UnityEvent solved = new UnityEvent();

        public bool IsSolved => GameState.IsConsumed(persistentId);

        /// <summary>Null si se pueden girar las ruedas; si no, qué falta.</summary>
        public string BlockedReason()
        {
            foreach (RepairSpot spot in requires)
                if (!spot.IsRepaired) return $"Antes: {spot.Prompt.ToLowerInvariant()}";
            return null;
        }

        void Update()
        {
            if (IsSolved) return;
            for (int i = 0; i < dials.Length; i++)
                if (dials[i].Index != solution[i]) return;
            if (BlockedReason() != null || !GameState.TryConsume(persistentId)) return;
            Messages.Show(solvedMessage);
            solved.Invoke();
        }
    }
}
