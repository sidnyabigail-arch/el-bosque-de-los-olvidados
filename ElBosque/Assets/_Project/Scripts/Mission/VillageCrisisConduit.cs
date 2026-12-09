using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed class VillageCrisisConduit : MonoBehaviour, IDamageable, IResonant
    {
        [SerializeField]
        VillageCrisis story;
        [SerializeField]
        int index;
        [SerializeField]
        GameObject closedRoot, socket, warning;
        string Cut => "valdara_casa_abrazadera_abierta_" + index;
        public bool IsAlive =>
            GameState.Reached(VillageCrisis.HouseEmpty) && !GameState.Reached(Cut) && !GameState.Reached(VillageCrisis.Pipe(index));
        public void Draw()
        {
            closedRoot.SetActive(IsAlive);
            socket.SetActive(GameState.Reached(Cut) && !GameState.Reached(VillageCrisis.Pipe(index)));
            if (GameState.Reached(VillageCrisis.Pipe(index)))
                warning.SetActive(false);
        }
        public void ShowWarning(bool value) => warning.SetActive(value && !GameState.Reached(VillageCrisis.Pipe(index)));
        void OnEnable() => Resonants.Register(this);
        void OnDisable() => Resonants.Unregister(this);
        public void TakeHit(Hit hit)
        {
            if (!IsAlive || hit.Source != story.Cat.gameObject)
                return;
            GameState.SetFlag(Cut);
            Draw();
            GameAudio.PlayAt(SoundKeys.CortezaRoots, transform.position);
            Messages.Show("Cede la raíz protectora y queda al descubierto la abrazadera del conducto.");
        }
        public float ResonanceDistance(Vector3 origin) => Vector3.Distance(origin, transform.position);
        public void Resonate(ResonancePulse pulse)
        {
            if (!GameState.Reached(Cut) || GameState.Reached(VillageCrisis.Pipe(index)) || !story.InCellar)
                return;
            GameAudio.PlayAt(SoundKeys.BellAnswer, transform.position);
            story.ClearedPipe(index);
        }
    }
}
