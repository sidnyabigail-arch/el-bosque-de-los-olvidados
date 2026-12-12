using ElBosque.Audio;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;
using static ElBosque.Mission.SwampInvestigation;

namespace ElBosque.Mission
{
    /// <summary>Cada conducto tiene un aviso físico, un golpe localizado y una ventana vulnerable al zarpazo.</summary>
    public sealed class SwampChorusPipe : MonoBehaviour, IDamageable, IResonant
    {
        [SerializeField]
        int index;
        [SerializeField]
        Transform shell, warning, seam;
        [SerializeField]
        CatMotor cat;
        [SerializeField]
        SwampInvestigation investigation;
        [SerializeField]
        Transform safeStep;
        float elapsed, openUntil, interval;
        bool released, audible, settled;
        public bool Broken => Has(Pipe + index);
        public bool IsAlive => Has(Recording) && !Broken && !Has(Off);
        public bool Open => Time.time < openUntil;
        void OnEnable() => Resonants.Register(this);
        void OnDisable() => Resonants.Unregister(this);
        void Start()
        {
            interval = 2.95f + index * .22f;
            elapsed = -index * .7f;
        }
        public float ResonanceDistance(Vector3 origin) => Vector3.Distance(transform.position + Vector3.up * .34f, origin);
        public void Resonate(ResonancePulse pulse)
        {
            if (!IsAlive)
                return;
            openUntil = Time.time + 3.5f;
            elapsed = -1f;
            released = false;
            Messages.Show("La máscara calla. El junco hendido tiembla al pie del conducto.");
        }
        public void TakeHit(Hit hit)
        {
            if (!IsAlive || !cat || hit.Source != cat.gameObject || !Open)
                return;
            GameState.SetFlag(Pipe + index);
            GameAudio.PlayAt(SoundKeys.ObjectBreak, transform.position);
            Messages.Show(Three(Pipe) ? "Los tres tubos quedan sin presión. La palanca se ha soltado."
                                      : "Cede el conducto. Una de las máscaras baja la cabeza.");
        }
        void Update()
        {
            if (Time.timeScale == 0)
                return;
            if (Broken || Has(Off))
            {
                if (!settled)
                {
                    shell.localRotation = Quaternion.Euler(27f, 0, 0);
                    shell.localScale = new Vector3(1f, .71f, 1f);
                    warning.gameObject.SetActive(false);
                    seam.gameObject.SetActive(false);
                    settled = true;
                }
                return;
            }
            float distance = Vector3.Distance(transform.position, cat.transform.position);
            bool active = IsAlive && distance < 5.5f;
            if (!active)
            {
                elapsed = -index * .7f;
                released = false;
                audible = false;
                warning.gameObject.SetActive(false);
                seam.gameObject.SetActive(false);
                shell.localRotation = Quaternion.identity;
                return;
            }
            elapsed += Time.deltaTime;
            float warningSeconds = TimoMachineQuest.Rewarded ? 1.65f : .9f;
            float warningProgress = Mathf.Clamp01((elapsed - interval + warningSeconds) / warningSeconds);
            bool windup = elapsed >= interval - warningSeconds && elapsed < interval;
            bool blink = windup && !Open;
            warning.gameObject.SetActive(blink);
            warning.localScale = Vector3.one * Mathf.Lerp(.45f, 1f, warningProgress);
            shell.localRotation =
                Quaternion.Euler(blink ? -18f * Mathf.SmoothStep(0, 1, warningProgress) : 0, 0, 0);
            seam.gameObject.SetActive(Open);
            if (elapsed >= .6f && !audible && !Open)
            {
                audible = true;
                investigation.ChorusEcho(transform.position);
            }
            if (elapsed >= interval && !released)
            {
                released = true;
                if (!Open)
                {
                    GameAudio.PlayAt(SoundKeys.CortezaStrike, transform.position);
                    if (distance < .95f)
                    {
                        var health = cat.GetComponent<Health>();
                        health.TakeHit(new Hit { Source = gameObject,
                                                 Direction = (cat.transform.position - transform.position).normalized,
                                                 Amount = 1 });
                        if (!health.IsAlive)
                        {
                            health.Restore();
                            cat.Teleport(safeStep.position, safeStep.rotation);
                            Messages.Show("Timo te lleva a las tablas secas. Los conductos que cedieron siguen rotos.");
                        }
                    }
                    openUntil = Time.time + 1.1f;
                }
            }
            if (elapsed >= interval + .65f)
            {
                elapsed = 0;
                released = false;
                audible = false;
            }
        }
    }
}
