using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Muestra un objeto solo en una fase del recorrido (§9.3): desde un hito hasta otro. Así Mora
    /// espera en la entrada, luego en la plaza y al final en el patio, sin rutinas ni IA.
    /// </summary>
    public class FlagGate : MonoBehaviour
    {
        [SerializeField] GameObject target;
        [Tooltip("Visible a partir de este hito; vacío = desde el principio.")]
        [SerializeField] string shownFrom;
        [Tooltip("Se oculta a partir de este hito; vacío = nunca.")]
        [SerializeField] string hiddenFrom;

        void Awake() => Refresh();

        void Update() => Refresh();

        void Refresh()
        {
            bool visible = (string.IsNullOrEmpty(shownFrom) || GameState.Reached(shownFrom))
                && (string.IsNullOrEmpty(hiddenFrom) || !GameState.Reached(hiddenFrom));
            if (target.activeSelf != visible) target.SetActive(visible);
        }
    }
}
