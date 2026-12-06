using System;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Salud contada en impactos (§10.3: el gato aguanta 3; la Corteza, 5 desde el 2026-11-26: ver Corteza.Hits). Tras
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
        /// <summary>Golpes aceptados desde el arranque (quien golpea sabe así si el suyo contó).</summary>
        public int HitsTaken { get; private set; }
        /// <summary>Segundos de protección que quedan tras el último impacto.</summary>
        public float ProtectionRemaining => Mathf.Max(0f, protectedUntil - Time.time);
        public float ProtectionSeconds => hitProtection;

        void Awake() => current = maxHits;

        public void TakeHit(Hit hit)
        {
            if (!IsAlive || Time.time < protectedUntil || (Invulnerable?.Invoke() ?? false)) return;
            current = Mathf.Max(0, current - Mathf.Max(1, hit.Amount));
            protectedUntil = Time.time + hitProtection;
            HitsTaken++;
            Damaged?.Invoke(hit);
            if (current == 0) Died?.Invoke();
        }

        /// <summary>
        /// Cambia cuántos impactos aguanta, también en las escenas guardadas con otro valor (la Corteza lo fija en su Awake).
        /// Si estaba entera, sigue entera; si ya había perdido salud (o se cargó vencida), no se cura.
        /// </summary>
        public void SetMaxHits(int hits)
        {
            hits = Mathf.Max(1, hits);
            bool full = current == maxHits;
            maxHits = hits;
            if (full) current = maxHits;
        }

        /// <summary>Deja la salud a cero sin avisos (estado restaurado de una partida).</summary>
        public void SetEmpty() => current = 0;

        /// <summary>Recupera el estado que tenía el gato al entrar en un ensayo aislado.</summary>
        public void Restore(int hits, float remainingProtection)
        {
            current = Mathf.Clamp(hits, 0, maxHits);
            protectedUntil = Time.time + Mathf.Max(0f, remainingProtection);
        }

        public void Restore()
        {
            current = maxHits;
            protectedUntil = 0f;
        }
    }
}
