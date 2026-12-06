using ElBosque.Audio;
using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.Interaction
{
    public sealed class MillMechanismSound : MonoBehaviour
    {
        [SerializeField]
        CameraDirector director;
        [SerializeField]
        RailPushable crate;
        [SerializeField]
        Lever lever;
        float untilKnock;

        void Update()
        {
            if (lever.IsOn || director.Zone == null || director.Zone.ZoneId != "valdara.molino.vestibulo" ||
                director.Target != CameraDirector.Mode.Ter)
            {
                untilKnock = .6f;
                return;
            }
            if (Time.timeScale == 0 || (untilKnock -= Time.deltaTime) > 0)
                return;
            var source = crate.AtEnd ? lever.InteractionPoint : crate.InteractionPoint;
            GameAudio.PlayAt(SoundKeys.DialClick, source, 0, .65f);
            GameAudio.PlayAt(SoundKeys.DialClick, source, .23f, .36f);
            untilKnock = 3.4f;
        }
    }
}
