using System;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Salud contada en impactos (§10.3: el gato aguanta 3 y la Corteza 3 ataques ligeros). Tras
    /// recibir un golpe hay una breve protección para no encajar varios en el mismo instante (§10.7).
    /// </summary>
    public class Health : MonoBehaviour, IDamageable
    {
        [SerializeField, Min(1)] int maxHits = 3;
        [Tooltip("Segundos de protección tras cada impacto.")]
        [SerializeField] float hitProtection = 0.6f;

        int current;
        float protectedUntil;

        /// <summary>Invulnerabilidad externa, p. ej. la ventana de la esquiva.</summary>
        public Func<bool> Invulnerable;
        public event Action<Hit> Damaged;
        public event Action Died;

        public int Current => current;
        public int Max => maxHits;
        public bool IsAlive => current > 0;

        void Awake() => current = maxHits;

        public void TakeHit(Hit hit)
        {
            if (!IsAlive || Time.time < protectedUntil || (Invulnerable?.Invoke() ?? false)) return;
            current = Mathf.Max(0, current - Mathf.Max(1, hit.Amount));
            protectedUntil = Time.time + hitProtection;
            Damaged?.Invoke(hit);
            if (current == 0) Died?.Invoke();
        }

        /// <summary>Deja la salud a cero sin avisos (estado restaurado de una partida).</summary>
        public void SetEmpty() => current = 0;

        public void Restore()
        {
            current = maxHits;
            protectedUntil = 0f;
        }
    }
}
