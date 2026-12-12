using System;
using System.Collections;
using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Pueblo vivo, interacción 1: Lira leyendo en su mesa (biblioteca). Verbo de gato: dar un manotazo a la ficha que Lira
    /// acaba de corregir. La ficha sale en arco por encima de la mesa y Lira la atrapa al vuelo, dice dos o tres líneas con su
    /// voz (se corrige a sí misma) y la devuelve a su sitio. Sin encargo, sin objetivo en el HUD y sin recompensa.
    /// <list type="bullet">
    /// <item>Disponible desde la primera visita (C01.04) hasta <see cref="hiddenFrom"/> (lira_espera, que abre C04.01 con la
    /// Lira del puesto de la sala: esta Lira lectora se esconde entonces y no tapa su escena).</item>
    /// <item>Después del pliegue (<see cref="afterFlag"/>, pip_desplazado) la costumbre cambia: Lira duda ante la ficha, la mira
    /// más de la cuenta y la deja aparte, en el platillo, sin explicar por qué. Ese cambio se guarda en una marca
    /// (<see cref="ApartFlag"/>), así que sobrevive a guardar y cargar.</item>
    /// <item>Accesibilidad: con movimiento reducido (Vfx.ReducedMotion) la ficha cambia de sitio sin vuelo ni aleteo; todo el
    /// sentido está también en las líneas (nada depende de ver el arco).</item>
    /// </list>
    /// </summary>
    public class PuebloVivoLiraLectura : Interactable
    {
        /// <summary>Marca: la ficha corregida ya está en el platillo (se hizo después del pliegue).</summary>
        public const string ApartFlag = "pueblo_vivo.lira.ficha_aparte";
        /// <summary>Eventos consumidos: ya se vio la versión larga de cada estado; las siguientes veces es una sola línea.</summary>
        public const string SeenBefore = "pueblo_vivo.lira.antes_visto";
        public const string SeenAfter = "pueblo_vivo.lira.despues_visto";

        [SerializeField] DialogueRunner runner;
        [Tooltip("Nodos: antes, antes_otra, despues, despues_otra.")]
        [SerializeField] DialogueAsset dialogue;
        [SerializeField] string speaker = "Lira";
        [SerializeField] NpcAnimator lira;
        [Header("La ficha")]
        [SerializeField] Transform card;
        [Tooltip("Dónde descansa sobre la mesa.")]
        [SerializeField] Transform cardRest;
        [Tooltip("Dónde se deja después del pliegue (el platillo).")]
        [SerializeField] Transform cardApart;
        [Tooltip("Dónde la sostiene en alto: delante de su barbilla (sus manos quedan dentro de la silueta de la cabeza).")]
        [SerializeField] Transform cardHand;
        [Header("Cuándo")]
        [SerializeField] string afterFlag = "pip_desplazado";
        [Tooltip("Deja de ofrecerse a partir de este hito: empieza la escena principal de Lira.")]
        [SerializeField] string hiddenFrom = "lira_espera";
        [SerializeField] string prompt = "Dar un manotazo a la ficha";

        bool busy;
        Transform home;
        Coroutine routine;

        public bool IsRunning => busy;
        public override string Prompt => prompt;

        bool After => !string.IsNullOrEmpty(afterFlag) && GameState.Reached(afterFlag);

        protected override void OnEnable()
        {
            base.OnEnable();
            if (card != null && home == null) home = card.parent;
            PlaceAtRest();
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            // Si se esconde la Lira lectora en mitad del gesto (lira_espera), la ficha no se queda en una mano que ya no está.
            if (busy) Abort();
        }

        void Update()
        {
            if (!busy) PlaceAtRest();
        }

        /// <summary>La ficha donde le toca según lo guardado: en la mesa, o en el platillo si ya se apartó.</summary>
        void PlaceAtRest()
        {
            if (card == null || cardRest == null) return;
            Transform spot = GameState.HasFlag(ApartFlag) && cardApart != null ? cardApart : cardRest;
            if (card.parent != home && home != null) card.SetParent(home, true);
            if ((card.position - spot.position).sqrMagnitude > 1e-6f || Quaternion.Angle(card.rotation, spot.rotation) > .01f)
                card.SetPositionAndRotation(spot.position, spot.rotation);
        }

        void Abort()
        {
            if (routine != null) StopCoroutine(routine);
            routine = null;
            busy = false;
            if (lira != null) lira.Stop();
            PlaceAtRest();
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (busy || (runner != null && runner.IsRunning) || Cutscene.AnyPlaying) return Availability.Hidden;
            if (!string.IsNullOrEmpty(hiddenFrom) && GameState.Reached(hiddenFrom)) return Availability.Hidden;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (busy || card == null || dialogue == null || runner == null) return null;
            Vector3 toCard = Vector3.ProjectOnPlane(InteractionPoint - interactor.transform.position, Vector3.up);
            if (toCard.sqrMagnitude > 1e-4f) interactor.Motor.FaceTowards(toCard);
            routine = StartCoroutine(Run(After));
            return null;
        }

        static IEnumerator Wait(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
        }

        string NodeFor(bool after)
        {
            string key = after ? SeenAfter : SeenBefore;
            bool first = GameState.TryConsume(key);
            return (after ? "despues" : "antes") + (first ? "" : "_otra");
        }

        IEnumerator Run(bool after)
        {
            busy = true;
            bool still = ElBosque.Vfx.Vfx.ReducedMotion;
            string node = NodeFor(after);
            bool shortVersion = node.EndsWith("_otra", StringComparison.Ordinal);

            // 1. El manotazo: la mano del gato llega a la ficha y esta sale volando por encima de la mesa, hasta Lira, que la
            //    atrapa al vuelo y la sostiene ante la cara.
            yield return Wait(.32f);
            GameAudio.PlayAt(SoundKeys.NotebookPage, card.position);
            if (still) card.SetPositionAndRotation(cardHand.position, cardHand.rotation);
            else yield return Fly(card, () => cardHand.position, cardHand.rotation, .30f, .95f, 34f);
            card.SetParent(cardHand, true);
            GameAudio.PlayAt(SoundKeys.NotebookPage, card.position, 0f, .7f);
            yield return Wait(.25f);
            // Después del pliegue la mira un rato antes de decir nada.
            if (after && !shortVersion) yield return Wait(1.5f);

            // 2. Sus líneas (dos o tres, o una sola si ya las oyó).
            runner.BeginAt(dialogue, speaker, dialogue.Find(node));
            float guard = 120f;
            while (runner.IsRunning && guard > 0f) { guard -= Time.deltaTime; yield return null; }
            yield return Wait(.25f);

            // 3. La devuelve a su sitio, o la deja aparte si ya no es el mismo pueblo.
            Transform spot = after && cardApart != null ? cardApart : cardRest;
            card.SetParent(home, true);
            if (still) card.SetPositionAndRotation(spot.position, spot.rotation);
            else yield return Fly(card, () => spot.position, spot.rotation, .22f, .7f, 16f);
            GameAudio.PlayAt(SoundKeys.Place, card.position, 0f, .6f);
            if (after) GameState.SetFlag(ApartFlag);
            busy = false;
            routine = null;
        }

        /// <summary>Vuelo en arco de la ficha, con un aleteo suave. El destino se vuelve a pedir cada fotograma (la mano se mueve).</summary>
        static IEnumerator Fly(Transform item, Func<Vector3> to, Quaternion toRotation, float arc, float seconds, float flutter)
        {
            Vector3 from = item.position;
            Quaternion fromRotation = item.rotation;
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                float k = Mathf.Clamp01(t / seconds);
                float ease = k * k * (3f - 2f * k);
                Vector3 p = Vector3.Lerp(from, to(), ease);
                p.y += Mathf.Sin(k * Mathf.PI) * arc;
                Quaternion wobble = Quaternion.Euler(Mathf.Sin(k * Mathf.PI * 2.4f) * flutter, 0f, Mathf.Sin(k * Mathf.PI * 1.6f) * flutter * .6f);
                item.SetPositionAndRotation(p, Quaternion.Slerp(fromRotation, toRotation, ease) * wobble);
                yield return null;
            }
            item.SetPositionAndRotation(to(), toRotation);
        }
    }
}
