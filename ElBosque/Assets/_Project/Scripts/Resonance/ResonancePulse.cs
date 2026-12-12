using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Player;
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Pulso de resonancia libre (H07, §10.3): radio de 2,5 m y 4 s de enfriamiento. Revela
    /// conexiones activas e interrumpe sujeciones débiles; no es un detector universal de verdad.
    /// Nunca se agota de forma permanente (invariante 7 de §12.6).
    /// En combate es una acción más del gato: no sale en medio de un golpe (antes de su punto de corte), de una esquiva ni
    /// de un golpe recibido; la pulsación se guarda 0,12 s y sale al acabar. Lo que interrumpe lo enseña cada Corteza
    /// (CortezaReaction: efecto y tambaleo; CortezaSounds: su sonido).
    /// </summary>
    public class ResonancePulse : MonoBehaviour
    {
        [SerializeField] PlayerInputReader input;
        [SerializeField] CatMotor motor;
        [SerializeField] Health health;
        [SerializeField] CameraDirector director;
        [SerializeField] float radius = 2.5f;
        [SerializeField] float cooldown = 4f;
        [Tooltip("Anillo de primitivas de los constructores antiguos: ya no se enciende, lo dibuja el efecto PulsoResonancia (ElBosque.Vfx).")]
        [SerializeField] Transform ringVisual;
        [SerializeField] float originHeight = 0.5f;

        float readyAt;
        float pressedUntil = -1f;
        CatCombat combat;
        readonly List<IResonant> inRange = new List<IResonant>();

        public float Radius => radius;
        public float Cooldown => cooldown;
        public float CooldownRemaining => Mathf.Max(0f, readyAt - Time.time);
        public int PulsesFired { get; private set; }
        /// <summary>Cuántas cosas respondieron al último pulso.</summary>
        public int LastResponders { get; private set; }

        Vector3 Origin => transform.position + Vector3.up * originHeight;
        internal bool CanReachNow(IResonant target) => isActiveAndEnabled && CanPulse && target.ResonanceDistance(Origin) <= radius;

        bool CanPulse => input.IsGameplay && (director.Target == CameraDirector.Mode.Iso || director.AllowTerResonance) && director.IsCameraSafe
            && !motor.IsBusy && health.IsAlive && Time.time >= readyAt && (combat == null || !combat.BlocksPulse);

        void Awake()
        {
            combat = GetComponent<CatCombat>();
            if (ringVisual != null) ringVisual.gameObject.SetActive(false);
        }

        void Update()
        {
            if (input.ResonatePressedThisFrame)
            {
                pressedUntil = Time.time + CatMoves.Pulse.Buffer;
                CombatLog.Add($"pulsa resonancia (enfriamiento {CooldownRemaining:0.00} s)");
            }
            if (Time.time <= pressedUntil && CanPulse) Fire();
        }

        void Fire()
        {
            pressedUntil = -1f;
            readyAt = Time.time + cooldown;
            PulsesFired++;
            Vector3 origin = Origin;
            GameAudio.PlayAt(SoundKeys.BellRing, origin);
            Vfx.Vfx.Play(VfxKey.PulsoResonancia, transform.position, transform.forward, radius / 2.5f);
            // Se copia la lista: responder a un pulso puede activar o desactivar objetos.
            inRange.Clear();
            foreach (IResonant resonant in Resonants.All)
            {
                if (resonant.ResonanceDistance(origin) <= radius) inRange.Add(resonant);
            }
            LastResponders = inRange.Count;
            CombatLog.Add($"pulso de resonancia: {inRange.Count} en el radio");
            foreach (IResonant resonant in inRange) resonant.Resonate(this);

        }
    }
}
