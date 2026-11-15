using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>Un golpe: quién lo da, hacia dónde empuja y cuántos impactos resta.</summary>
    public struct Hit
    {
        public GameObject Source;
        public Vector3 Direction;
        public int Amount;
    }

    public interface IDamageable
    {
        bool IsAlive { get; }

        void TakeHit(Hit hit);
    }
}
