using System.Collections;
using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Dialogue;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Ventana de memoria de la restauración (C03.04): un marco de luz con la casa de Pip, pálida, y la señal de refugio
    /// encendida a su lado. Se abre una sola vez al activarse este objeto (<c>StoryBeat.reveal</c>), mira hacia la cámara,
    /// dura lo que el diálogo de la restauración (con un mínimo y un máximo) y se cierra. Al cargar ya no aparece.
    /// La prueba de vida no depende de ella: la anota el momento de la restauración (§12.6, invariante 9).
    /// </summary>
    public class MemoryWindow : MonoBehaviour
    {
        [SerializeField] string persistentId;
        [Tooltip("Marco y contenido; su eje Z apunta hacia dentro del cuadro (lejos de quien mira).")]
        [SerializeField] Transform vision;
        [Tooltip("Luz de la señal de refugio: late mientras dura.")]
        [SerializeField] Light refuge;
        [SerializeField] DialogueRunner runner;
        [SerializeField] float minSeconds = 7f;
        [SerializeField] float maxSeconds = 40f;
        [SerializeField] float openSeconds = 1.1f;
        [SerializeField] float closeSeconds = 1.4f;

        /// <summary>Está a la vista ahora. Para pruebas.</summary>
        public bool Showing { get; private set; }

        void OnEnable()
        {
            vision.gameObject.SetActive(false);
            // Un momento ya vivido se vuelve a activar en el primer fotograma al cargar la partida: entonces no hay nada que ver.
            if (GameState.TryConsume(persistentId) && Time.timeSinceLevelLoad > 0.2f) StartCoroutine(Show());
        }

        void OnDisable() => Showing = false;

        IEnumerator Show()
        {
            Showing = true;
            Vector3 full = vision.localScale;
            float light = refuge != null ? refuge.intensity : 0f;
            Camera view = Camera.main;
            if (view != null)
            {
                Vector3 away = vision.position - view.transform.position;
                away.y = 0f;
                if (away.sqrMagnitude > 1e-4f) vision.rotation = Quaternion.LookRotation(away);
            }
            vision.localScale = full * 0.01f;
            vision.gameObject.SetActive(true);
            GameAudio.PlayAt(SoundKeys.MemoryWindow, vision.position);

            for (float t = 0f; t < 1f; t += Time.deltaTime / Mathf.Max(0.05f, openSeconds))
            {
                Set(full, light, Mathf.SmoothStep(0f, 1f, t), 0f);
                yield return null;
            }
            for (float shown = 0f; shown < maxSeconds && (shown < minSeconds || (runner != null && runner.IsRunning)); shown += Time.deltaTime)
            {
                Set(full, light, 1f, shown);
                yield return null;
            }
            for (float t = 0f; t < 1f; t += Time.deltaTime / Mathf.Max(0.05f, closeSeconds))
            {
                Set(full, light, 1f - Mathf.SmoothStep(0f, 1f, t), 0f);
                yield return null;
            }
            vision.gameObject.SetActive(false);
            vision.localScale = full;
            if (refuge != null) refuge.intensity = light;
            Showing = false;
        }

        void Set(Vector3 full, float light, float open, float time)
        {
            // Se abre a lo ancho antes que a lo alto, como una cortina.
            vision.localScale = new Vector3(full.x * Mathf.Max(0.01f, Mathf.Sqrt(open)), full.y * Mathf.Max(0.01f, open), full.z);
            if (refuge != null) refuge.intensity = light * open * (0.85f + 0.15f * Mathf.Sin(time * 2.1f));
        }
    }
}
