using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Dos variantes preparadas de un sector (§12.3): la presente y la afectada. Aspecto, colisiones
    /// e interacciones cambian juntos porque cada variante es un grupo completo que se activa entero.
    /// Quien la aplica se asegura antes de que el gato no está dentro (en el sandbox, al dormir).
    /// </summary>
    public class SectorVariant : MonoBehaviour
    {
        [Tooltip("Aspecto antes de resolverse (p. ej. el depósito sellado durante la noche). Opcional.")]
        [SerializeField] GameObject pending;
        [SerializeField] GameObject present;
        [SerializeField] GameObject affected;

        [Tooltip("Si se recupera la variante afectada, también al cargar reaparece la presente.")]
        [SerializeField] string clearedBy;

        public bool IsAffected { get; private set; }

        public void Apply(bool affectedVariant)
        {
            affectedVariant &= string.IsNullOrEmpty(clearedBy) || !GameState.Reached(clearedBy);
            IsAffected = affectedVariant;
            if (pending != null) pending.SetActive(false);
            if (present != null) present.SetActive(!affectedVariant);
            if (affected != null) affected.SetActive(affectedVariant);
        }
    }
}
