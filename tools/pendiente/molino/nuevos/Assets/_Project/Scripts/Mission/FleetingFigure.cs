using System.Collections;
using ElBosque.Audio;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Figura que cruza al fondo una sola vez (C03.03): anda por su camino sin prisa, se detiene ante la abertura, se vuelve
    /// hacia el gato y baja por ella. No ataca, no bloquea el paso y no lleva golpe de efecto: solo sus pasos, siempre al
    /// mismo ritmo. Empieza al activarse este objeto (<c>StoryBeat.reveal</c>) y queda registrada: ni al releer ni al cargar
    /// vuelve a aparecer.
    /// </summary>
    public class FleetingFigure : MonoBehaviour
    {
        [SerializeField] string persistentId;
        [Tooltip("Evento que se consume cuando ya ha bajado (o al cargar sin verla): lo que depende de haberla visto irse.")]
        [SerializeField] string goneId;
        [Tooltip("Lo que se ve andar (sin colisión); está oculto salvo mientras cruza.")]
        [SerializeField] Transform figure;
        [Tooltip("Por dónde pasa, en orden; el último punto es la abertura.")]
        [SerializeField] Transform[] path;
        [Tooltip("A quién mira antes de irse (el gato).")]
        [SerializeField] Transform watched;
        [Tooltip("Algo suelto que se mueve con el golpe (opcional).")]
        [SerializeField] Transform rattled;

        [Header("Ritmo")]
        [SerializeField] float delay = 1.1f;
        [SerializeField] float speed = 0.42f;
        [SerializeField] float turnSpeed = 260f;
        [Tooltip("Segundos quieta, mirando al gato.")]
        [SerializeField] float pauseSeconds = 1.1f;
        [SerializeField] float sinkSeconds = 1.2f;
        [SerializeField] float sinkDepth = 1.1f;
        [Tooltip("Metros por paso (la zancada de su animación): el sonido sigue a los pies.")]
        [SerializeField] float stepLength = 0.1f;
        [SerializeField, Range(0f, 1f)] float stepVolume = 0.22f;

        /// <summary>Está cruzando ahora. Para pruebas.</summary>
        public bool Crossing { get; private set; }

        void OnEnable()
        {
            figure.gameObject.SetActive(false);
            // Un momento ya vivido se vuelve a activar en el primer fotograma al cargar la partida: entonces no hay nada que ver.
            bool fresh = GameState.TryConsume(persistentId);
            if (fresh && Time.timeSinceLevelLoad > 0.2f) StartCoroutine(Cross());
            else Gone();
        }

        void OnDisable() => Crossing = false;

        IEnumerator Cross()
        {
            Crossing = true;
            if (rattled != null) StartCoroutine(Rattle());
            yield return new WaitForSeconds(delay);

            figure.position = path[0].position;
            if (path.Length > 1) figure.rotation = Heading(path[1].position - path[0].position);
            figure.gameObject.SetActive(true);
            float sinceStep = stepLength;
            for (int i = 1; i < path.Length; i++)
            {
                Vector3 to = path[i].position;
                Quaternion heading = Heading(to - figure.position);
                while ((to - figure.position).sqrMagnitude > 1e-4f)
                {
                    float dt = Time.deltaTime;
                    figure.position = Vector3.MoveTowards(figure.position, to, speed * dt);
                    figure.rotation = Quaternion.RotateTowards(figure.rotation, heading, turnSpeed * dt);
                    sinceStep += speed * dt;
                    if (sinceStep >= stepLength)
                    {
                        sinceStep -= stepLength;
                        GameAudio.PlayAt(SoundKeys.StepWood, figure.position, 0f, stepVolume);
                    }
                    yield return null;
                }
            }

            // Se vuelve despacio hacia el gato y se queda mirando.
            for (float t = 0f; t < pauseSeconds; t += Time.deltaTime)
            {
                figure.rotation = Quaternion.RotateTowards(figure.rotation, Heading(watched.position - figure.position), turnSpeed * 0.5f * Time.deltaTime);
                yield return null;
            }
            Vector3 end = figure.position;
            for (float t = 0f; t < 1f; t += Time.deltaTime / Mathf.Max(0.05f, sinkSeconds))
            {
                figure.position = end + Vector3.down * (sinkDepth * Mathf.SmoothStep(0f, 1f, t));
                yield return null;
            }
            figure.gameObject.SetActive(false);
            Crossing = false;
            Gone();
        }

        void Gone()
        {
            if (!string.IsNullOrEmpty(goneId)) GameState.TryConsume(goneId);
        }

        IEnumerator Rattle()
        {
            Quaternion rest = rattled.localRotation;
            for (float t = 0f; t < 0.5f; t += Time.deltaTime)
            {
                float fade = 1f - t / 0.5f;
                rattled.localRotation = rest * Quaternion.Euler(Mathf.Sin(t * 70f) * 5f * fade, 0f, Mathf.Sin(t * 53f) * 4f * fade);
                yield return null;
            }
            rattled.localRotation = rest;
        }

        static Quaternion Heading(Vector3 direction)
        {
            direction.y = 0f;
            return direction.sqrMagnitude > 1e-6f ? Quaternion.LookRotation(direction) : Quaternion.identity;
        }
    }
}
