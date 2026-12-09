using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    // El golpe alcanza la raíz delantera; el pulso debe llegar al relieve mientras las astas descansan.
    public sealed class GardenBinding : MonoBehaviour, IDamageable, IResonant
    {
        [SerializeField] GardenGuardian guardian;
        [SerializeField] string sign;
        [SerializeField] Transform knot;
        [SerializeField] Collider rootCollider;
        [SerializeField] GameObject openSign;
        public bool Freed => GameState.HasFlag(sign + ".libre");
        bool Cut => GameState.HasFlag(sign + ".cortada");
        public bool IsAlive => guardian.InEncounter && !Freed && !Cut;
        public bool CanRelease => guardian.InEncounter && Cut && !Freed;
        public void Draw()
        {
            bool sealedHere = GardenGreenhouse.Finished && !Freed;
            knot.gameObject.SetActive(sealedHere && !Cut);
            rootCollider.enabled = sealedHere && !Cut;
            openSign.SetActive(sealedHere && Cut && guardian.Window);
        }
        void OnEnable() => Resonants.Register(this);
        void OnDisable() => Resonants.Unregister(this);
        public void TakeHit(Hit hit)
        {
            if (!IsAlive || hit.Source != guardian.Cat.gameObject) return;
            GameState.SetFlag(sign + ".cortada");
            Draw();
            GameAudio.PlayAt(SoundKeys.CortezaRoots, transform.position);
            Messages.Show("La raíz se abre. Cuando las astas reposan, el relieve responde a la campanilla.");
        }
        public float ResonanceDistance(Vector3 origin) => CanRelease ? Vector3.Distance(origin,transform.position) : float.PositiveInfinity;
        public void Resonate(ResonancePulse pulse)
        {
            if (!CanRelease || pulse.gameObject != guardian.Cat.gameObject) return;
            if (!guardian.Window)
            {
                Messages.Show("Las astas siguen tensas. Espera a que el sello vuelva a abrirse.");
                return;
            }
            GameState.SetFlag(sign + ".libre");
            GameAudio.PlayAt(SoundKeys.BellAnswer, transform.position);
            Draw();
            guardian.ReleasedBinding();
        }
    }
}
