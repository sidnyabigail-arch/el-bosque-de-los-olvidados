using ElBosque.Audio;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Resonance
{
    /// <summary>
    /// Conexión de raíces que solo se ve tras un pulso (§9.7: «una conexión blanca entra bajo la
    /// puerta»). Es una pista, no una ruta dibujada hasta el final: se apaga a los pocos segundos.
    /// </summary>
    [RequireComponent(typeof(LineRenderer))]
    public class ResonantConnection : MonoBehaviour, IResonant
    {
        [SerializeField] float revealSeconds = 6f;
        [SerializeField] string discoveredFlag;

        LineRenderer line;
        float visibleUntil;
        Vector3[] points;

        public bool IsRevealed => line.enabled;

        void Awake()
        {
            line = GetComponent<LineRenderer>();
            line.useWorldSpace = true;
            points = new Vector3[line.positionCount];
            line.GetPositions(points);
            line.enabled = false;
        }

        void OnEnable() => Resonants.Register(this);

        void OnDisable() => Resonants.Unregister(this);

        void Update()
        {
            if (line.enabled && Time.time >= visibleUntil) line.enabled = false;
        }

        public float ResonanceDistance(Vector3 origin)
        {
            float best = float.PositiveInfinity;
            for (int i = 1; i < points.Length; i++)
            {
                Vector3 a = points[i - 1];
                Vector3 ab = points[i] - a;
                float t = Mathf.Clamp01(Vector3.Dot(origin - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
                best = Mathf.Min(best, Vector3.Distance(origin, a + ab * t));
            }
            return best;
        }

        public void Resonate(ResonancePulse pulse)
        {
            line.enabled = true;
            if (!string.IsNullOrEmpty(discoveredFlag)) GameState.SetFlag(discoveredFlag);
            visibleUntil = Time.time + revealSeconds;
            GameAudio.PlayAt(SoundKeys.BellAnswer, line.bounds.center, SoundKeys.AnswerDelay);
        }
    }
}
