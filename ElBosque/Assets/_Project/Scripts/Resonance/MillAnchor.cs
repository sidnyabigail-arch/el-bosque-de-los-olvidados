using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.Events;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Ancla local del molino (§9.6–9.7, pasos 11–12): con el soporte reparado y los símbolos en
    /// orden, el pulso de resonancia restaura su circuito una sola vez. Es un circuito propio: no
    /// usa la capacidad de la red de la aldea.
    /// </summary>
    public class MillAnchor : MonoBehaviour, IResonant
    {
        [SerializeField] string persistentId;
        [SerializeField] SymbolLock symbols;
        [Tooltip("Visible una vez restaurado (también tras cargar).")]
        [SerializeField] GameObject[] restoredVisuals;
        [SerializeField] UnityEvent restored = new UnityEvent();

        public bool IsRestored => GameState.IsConsumed(persistentId);
        public UnityEvent Restored => restored;

        void Start() => Show();

        void OnEnable() => Resonants.Register(this);

        void OnDisable() => Resonants.Unregister(this);

        public float ResonanceDistance(Vector3 origin) => Vector3.Distance(origin, transform.position);

        public void Resonate(ResonancePulse pulse)
        {
            if (IsRestored) return;
            if (!symbols.IsSolved)
            {
                Messages.Show(symbols.BlockedReason() ?? "El soporte vibra, pero los símbolos no siguen el diagrama");
                GameAudio.PlayAt(SoundKeys.BellNoAnswer, transform.position, SoundKeys.AnswerDelay);
                return;
            }
            GameState.TryConsume(persistentId);
            Show();
            restored.Invoke();
            GameAudio.PlayAt(SoundKeys.BellAnswer, transform.position, SoundKeys.AnswerDelay);
        }

        void Show()
        {
            foreach (GameObject visual in restoredVisuals) visual.SetActive(IsRestored);
        }
    }
}
