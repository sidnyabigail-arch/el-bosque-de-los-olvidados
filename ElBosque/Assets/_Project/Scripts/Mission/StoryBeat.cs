using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Momento único del recorrido (el golpe al cerrar el diario, las voces del molino): se dispara
    /// desde un evento de escena, espera a que la cámara esté estable y haya control (§11.7) y queda
    /// registrado para no repetirse al volver a leer ni al cargar.
    /// </summary>
    public class StoryBeat : MonoBehaviour
    {
        [SerializeField] string persistentId;
        [SerializeField] CameraDirector director;
        [SerializeField] PlayerInputReader input;
        [SerializeField] string setFlag;
        [SerializeField] string message;
        [Tooltip("Sacudida de cámara; 0 = ninguna.")]
        [SerializeField] float shake;
        [SerializeField] EvidenceDefinition evidence;
        [SerializeField] string evidenceWhere;
        [SerializeField] DialogueRunner runner;
        [SerializeField] DialogueAsset dialogue;
        [SerializeField] string speaker;
        [Tooltip("Se activa con el momento y sigue activo tras cargar.")]
        [SerializeField] GameObject reveal;
        [Tooltip("También se dispara solo al alcanzarse este hito (marca o evento consumido); vacío = solo desde un evento de escena.")]
        [SerializeField] string playWhen;

        bool pending;

        public bool HasPlayed => GameState.IsConsumed(persistentId);

        void Start()
        {
            if (HasPlayed && reveal != null) reveal.SetActive(true);
        }

        public void Play()
        {
            if (!HasPlayed) pending = true;
        }

        void Update()
        {
            if (!pending && !string.IsNullOrEmpty(playWhen) && GameState.Reached(playWhen) && !HasPlayed) pending = true;
            if (!pending || !director.IsCameraSafe || !input.IsGameplay || (runner != null && runner.IsRunning)) return;
            pending = false;
            if (!GameState.TryConsume(persistentId)) return;
            if (!string.IsNullOrEmpty(setFlag)) GameState.SetFlag(setFlag);
            if (shake > 0f) director.Shake(shake, 0.35f);
            // Hoy el único momento con sacudida es el golpe en la puerta al cerrar el diario del molino.
            if (shake > 0f) GameAudio.PlayAt(SoundKeys.Knock, transform.position);
            if (!string.IsNullOrEmpty(message)) Messages.Show(message);
            if (evidence != null) Notebook.Record(evidence, evidenceWhere);
            if (reveal != null) reveal.SetActive(true);
            if (dialogue != null) runner.Begin(dialogue, speaker);
        }
    }
}
