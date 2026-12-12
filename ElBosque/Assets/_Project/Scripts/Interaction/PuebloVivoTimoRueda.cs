using System.Collections;
using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Pueblo vivo, interacción 2 (después del pliegue): en el taller de Timo hay ahora una rueda de carrito de flores recién
    /// arreglada, montada en su soporte, con una etiqueta de papel en blanco atada al perno. Verbo de gato: olfatear la etiqueta.
    /// La etiqueta se balancea, la rueda da un cuarto de vuelta y Timo dice «Lo arreglé yo… pero ¿para quién?». No interpreta
    /// nada: no sabe de quién es. Sin encargo, sin objetivo en el HUD y sin recompensa.
    /// <list type="bullet">
    /// <item>La rueda y su soporte los pone la puerta de escena (pip_desplazado); el verbo se ofrece también desde entonces y se
    /// retira con <see cref="hiddenFrom"/> (nara_rutas_leidas), cuando C06 reclama a Timo y su taller.</item>
    /// <item>Primera vez: dos líneas; después, una. Se guarda como evento consumido (<see cref="SeenFirst"/>).</item>
    /// <item>Accesibilidad: con movimiento reducido (Vfx.ReducedMotion) ni balanceo ni giro: queda todo en la línea.</item>
    /// </list>
    /// </summary>
    public class PuebloVivoTimoRueda : Interactable
    {
        public const string SeenFirst = "pueblo_vivo.timo.rueda_vista";

        [SerializeField] DialogueRunner runner;
        [Tooltip("Nodos: despues, despues_otra.")]
        [SerializeField] DialogueAsset dialogue;
        [SerializeField] string speaker = "Timo";
        [SerializeField] NpcAnimator timo;
        [Header("La rueda")]
        [Tooltip("La etiqueta: gira sobre su ojal (el eje z local) como un péndulo.")]
        [SerializeField] Transform label;
        [Tooltip("La rueda: da un cuarto de vuelta sobre su eje (z local).")]
        [SerializeField] Transform wheel;
        [Header("Cuándo")]
        [SerializeField] string afterFlag = "pip_desplazado";
        [SerializeField] string hiddenFrom = "nara_rutas_leidas";
        [SerializeField] string prompt = "Olfatear la etiqueta";

        bool busy;
        Coroutine routine;
        Quaternion labelRest;
        Quaternion wheelRest;

        public bool IsRunning => busy;
        public override string Prompt => prompt;

        protected override void OnEnable()
        {
            base.OnEnable();
            if (label != null) labelRest = label.localRotation;
            if (wheel != null) wheelRest = wheel.localRotation;
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            if (routine != null) StopCoroutine(routine);
            routine = null;
            busy = false;
            if (label != null) label.localRotation = labelRest;
            if (wheel != null) wheel.localRotation = wheelRest;
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (busy || (runner != null && runner.IsRunning) || Cutscene.AnyPlaying) return Availability.Hidden;
            if (string.IsNullOrEmpty(afterFlag) || !GameState.Reached(afterFlag)) return Availability.Hidden;
            if (!string.IsNullOrEmpty(hiddenFrom) && GameState.Reached(hiddenFrom)) return Availability.Hidden;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (busy || dialogue == null || runner == null) return null;
            Vector3 toLabel = Vector3.ProjectOnPlane(InteractionPoint - interactor.transform.position, Vector3.up);
            if (toLabel.sqrMagnitude > 1e-4f) interactor.Motor.FaceTowards(toLabel);
            routine = StartCoroutine(Run());
            return null;
        }

        static IEnumerator Wait(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
        }

        IEnumerator Run()
        {
            busy = true;
            bool still = ElBosque.Vfx.Vfx.ReducedMotion;
            string node = GameState.TryConsume(SeenFirst) ? "despues" : "despues_otra";

            // 1. La nariz roza la etiqueta: se balancea, y la rueda se mueve un poco con el perno.
            yield return Wait(.45f);
            GameAudio.PlayAt(SoundKeys.Place, InteractionPoint, 0f, .5f);
            if (!still) yield return Swing();
            else yield return Wait(.3f);

            // 2. Timo habla: dos líneas la primera vez, una después.
            runner.BeginAt(dialogue, speaker, dialogue.Find(node));
            float guard = 120f;
            while (runner.IsRunning && guard > 0f) { guard -= Time.deltaTime; yield return null; }
            yield return Wait(.2f);
            if (timo != null) timo.Stop();
            busy = false;
            routine = null;
        }

        /// <summary>Péndulo amortiguado de la etiqueta (1,3 s) y un cuarto de vuelta de la rueda con su arranque suave.</summary>
        IEnumerator Swing()
        {
            const float seconds = 1.3f;
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                float k = t / seconds;
                if (label != null)
                    label.localRotation = labelRest * Quaternion.Euler(0f, 0f, 22f * Mathf.Exp(-3.2f * k) * Mathf.Sin(k * Mathf.PI * 5f));
                if (wheel != null)
                {
                    float ease = k * k * (3f - 2f * k);
                    wheel.localRotation = wheelRest * Quaternion.Euler(0f, 0f, 90f * ease);
                }
                yield return null;
            }
            if (label != null) label.localRotation = labelRest;
            // La rueda se queda donde la dejó el gato (un cuarto de vuelta más): no hace falta devolverla.
            if (wheel != null) wheelRest = wheel.localRotation;
        }
    }
}
