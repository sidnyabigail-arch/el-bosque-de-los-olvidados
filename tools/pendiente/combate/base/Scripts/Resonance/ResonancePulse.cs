using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Pulso de resonancia libre (H07, §10.3): radio de 2,5 m y 4 s de enfriamiento. Revela
    /// conexiones activas e interrumpe sujeciones débiles; no es un detector universal de verdad.
    /// Nunca se agota de forma permanente (invariante 7 de §12.6).
    /// </summary>
    public class ResonancePulse : MonoBehaviour
    {
        [SerializeField] PlayerInputReader input;
        [SerializeField] CatMotor motor;
        [SerializeField] Health health;
        [SerializeField] CameraDirector director;
        [SerializeField] float radius = 2.5f;
        [SerializeField] float cooldown = 4f;
        [Tooltip("Anillo que se expande hasta el radio del pulso.")]
        [SerializeField] Transform ringVisual;
        [SerializeField] float ringSeconds = 0.35f;
        [SerializeField] float originHeight = 0.5f;

        float readyAt;
        float ringTime = -1f;
        readonly List<IResonant> inRange = new List<IResonant>();

        public float Radius => radius;
        public float Cooldown => cooldown;
        public float CooldownRemaining => Mathf.Max(0f, readyAt - Time.time);
        public int PulsesFired { get; private set; }

        bool CanPulse => input.IsGameplay && director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe
            && !motor.IsBusy && health.IsAlive && Time.time >= readyAt;

        void Awake()
        {
            if (ringVisual != null) ringVisual.gameObject.SetActive(false);
        }

        void Update()
        {
            if (input.ResonatePressedThisFrame && CanPulse) Fire();
            AnimateRing();
        }

        void Fire()
        {
            readyAt = Time.time + cooldown;
            PulsesFired++;
            Vector3 origin = transform.position + Vector3.up * originHeight;
            GameAudio.PlayAt(SoundKeys.BellRing, origin);
            // Se copia la lista: responder a un pulso puede activar o desactivar objetos.
            inRange.Clear();
            foreach (IResonant resonant in Resonants.All)
            {
                if (resonant.ResonanceDistance(origin) <= radius) inRange.Add(resonant);
            }
            foreach (IResonant resonant in inRange) resonant.Resonate(this);

            ringTime = 0f;
            if (ringVisual != null) ringVisual.gameObject.SetActive(true);
        }

        void AnimateRing()
        {
            if (ringTime < 0f || ringVisual == null) return;
            ringTime += Time.deltaTime;
            float t = Mathf.Clamp01(ringTime / ringSeconds);
            float diameter = radius * 2f * Mathf.SmoothStep(0.1f, 1f, t);
            ringVisual.localScale = new Vector3(diameter, ringVisual.localScale.y, diameter);
            if (t < 1f) return;
            ringVisual.gameObject.SetActive(false);
            ringTime = -1f;
        }
    }
}
