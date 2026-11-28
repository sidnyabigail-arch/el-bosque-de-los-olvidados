using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Un golpe: quién lo da, hacia dónde empuja y cuántos impactos resta. Los golpes del gato dicen además cuánto empujan,
    /// qué paso de la cadena son (1 golpe, 2 revés, 3 remate; 0 = otro origen) y dónde tocan, para la reacción de lo golpeado.
    /// </summary>
    public struct Hit
    {
        public GameObject Source;
        public Vector3 Direction;
        public int Amount;
        /// <summary>Metros que retrocede lo golpeado (0 = lo decide él).</summary>
        public float Knockback;
        /// <summary>Paso de la cadena del gato: 1, 2 o 3. 0 si no es un golpe del gato.</summary>
        public int Chain;
        /// <summary>Punto de contacto; solo vale con <see cref="HasPoint"/>.</summary>
        public Vector3 Point;
        public bool HasPoint;
    }

    public interface IDamageable
    {
        bool IsAlive { get; }

        void TakeHit(Hit hit);
    }
}
