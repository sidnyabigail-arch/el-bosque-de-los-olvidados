using ElBosque.Audio;
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Dobla las tablas del marco, después las dos fachadas y el ala hacia la misma línea.</summary>
    [DefaultExecutionOrder(1001)]
    public class HouseFoldPerformance : MonoBehaviour
    {
        [System.Serializable]
        public class Fold
        {
            public Transform piece;
            public float start, seconds;
            public Vector3 endLocal, endRotation, scale;
            Vector3 origin, size;
            Quaternion rotation;
            public void Remember()
            {
                origin = piece.localPosition;
                size = piece.localScale;
                rotation = piece.localRotation;
            }
            public void Pose(float t)
            {
                float u = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(start, start + seconds, t));
                piece.SetLocalPositionAndRotation(Vector3.Lerp(origin, endLocal, u), rotation * Quaternion.Slerp(Quaternion.identity, Quaternion.Euler(endRotation), u));
                piece.localScale = Vector3.Scale(size, Vector3.Lerp(Vector3.one, scale, u));
            }
        }

        [SerializeField] Fold[] folds;
        [SerializeField] Transform threshold;
        [SerializeField] AudioClip creak, timber, splinters;
        Cutscene scene;
        AudioSource voice;
        VfxHandle chips, dust, trailingDust;
        int beat;
        bool listening;
        float master;

        void Awake()
        {
            scene = GetComponent<Cutscene>();
            voice = GetComponent<AudioSource>();
            foreach (Fold fold in folds) fold.Remember();
        }

        void LateUpdate()
        {
            if (!scene.ShowingSteps) { Release(); return; }
            if (!listening) { master = AudioListener.volume; listening = true; }
            float t = scene.CurrentTime;
            if (t < 3.14f) foreach (Fold fold in folds) fold.Pose(t);
            if (beat == 0 && t > .12f) { Sound(creak, .69f); beat++; }
            if (beat == 1 && t > .88f)
            {
                Sound(timber, .88f);
                chips = Burst(VfxKey.CortezaAstillas, new Vector3(.2f, .75f, -.15f), .95f);
                beat++;
            }
            if (beat == 2 && t > 1.52f)
            {
                Sound(creak, .73f);
                dust = Burst(VfxKey.PolvoAterrizaje, new Vector3(3.25f, .06f, -.25f), 1.85f);
                beat++;
            }
            if (beat == 3 && t > 2.30f)
            {
                Sound(splinters, .76f);
                trailingDust = Burst(VfxKey.PolvoFrenada, new Vector3(.1f, .04f, -.1f), 1.45f);
                beat++;
            }
            // Medio segundo sin el fondo de la aldea, también si el volumen inicial ya era bajo.
            float hush = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(2.88f, 3.18f, t));
            float back = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(3.78f, 4.35f, t));
            AudioListener.volume = master * (1f - hush + back);
        }

        VfxHandle Burst(VfxKey key, Vector3 offset, float scale) =>
            Vfx.Vfx.Play(key, threshold.TransformPoint(offset), -threshold.forward, scale, 0f);

        void Sound(AudioClip clip, float volume) => voice.PlayOneShot(clip, GameAudio.EffectsVolume * volume);

        void Release()
        {
            if (!listening) return;
            listening = false;
            AudioListener.volume = master;
            if (voice != null) voice.Stop();
            chips.StopImmediately();
            dust.StopImmediately();
            trailingDust.StopImmediately();
            beat = 0;
        }

        void OnDisable() => Release();
    }
}
