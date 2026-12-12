using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// El frente de agua del corto del canal del molino (C03.04). Una guía que mueve el corto (un paso «Mover») recorre la artesa
    /// desde la toma hasta las palas; los tramos de agua cuelgan de pivotes colocados al comienzo de cada tramo, con su eje z a lo
    /// largo del tramo, y se llenan hasta donde ha llegado la guía: el agua no aparece de golpe, avanza. Cuando la guía llega al
    /// final, la rueda, que hasta entonces seguía a su paso sin agua, toma impulso hasta su giro «con agua» y devuelve el mando al
    /// <see cref="Spinner"/> de siempre.
    /// Sin corto (partida cargada, corto omitido, autopruebas) la guía está aparcada en el final: todo lleno y la rueda a su
    /// giro normal desde el primer fotograma, así que no cambia nada de lo que ya se veía.
    /// </summary>
    public class CutsceneWaterFront : MonoBehaviour
    {
        [Tooltip("La guía que mueve el corto; aparcada en el final del recorrido cuando no hay corto.")]
        [SerializeField] Transform head;
        [Tooltip("Pivotes de los tramos, en orden de la toma a las palas. Su eje z (adelante) va a lo largo del tramo; se estiran en z de 0 a 1.")]
        [SerializeField] Transform[] reaches = new Transform[0];
        [Tooltip("Largo en horizontal de cada tramo, en metros.")]
        [SerializeField] float[] lengths = new float[0];
        [Tooltip("La caída sobre la rueda: solo está activa cuando el agua ha llegado a las palas.")]
        [SerializeField] GameObject fall;

        [Header("Rueda")]
        [SerializeField] Transform wheel;
        [SerializeField] Spinner wheelSpinner;
        [Tooltip("Giro de la rueda sin agua (grados por segundo, en sus ejes).")]
        [SerializeField] Vector3 degreesBefore = new Vector3(22.5f, 0f, 0f);
        [Tooltip("Giro de la rueda con agua.")]
        [SerializeField] Vector3 degreesAfter = new Vector3(50f, 0f, 0f);
        [SerializeField] float spinUpSeconds = 2.5f;

        bool coming;
        float spinUp;

        /// <summary>La guía que mueve el corto.</summary>
        public Transform Head => head;

        /// <summary>Comienzo del primer tramo, en la toma.</summary>
        public Vector3 Source => reaches.Length > 0 ? reaches[0].position : transform.position;

        /// <summary>Final del último tramo, sobre las palas.</summary>
        public Vector3 Mouth => reaches.Length > 0
            ? reaches[reaches.Length - 1].position + reaches[reaches.Length - 1].forward * lengths[reaches.Length - 1]
            : transform.position;

        /// <summary>El agua ya llegó a las palas (o no hay corto en marcha).</summary>
        public bool Arrived { get; private set; } = true;

        /// <summary>Fracción 0–1 del recorrido que lleva el frente (1 = ha llegado).</summary>
        public float Progress { get; private set; } = 1f;

        void LateUpdate()
        {
            if (head == null || reaches.Length == 0) return;
            float total = 0f, filled = 0f, last = 0f;
            for (int i = 0; i < reaches.Length; i++)
            {
                Transform pivot = reaches[i];
                if (pivot == null) continue;
                float length = i < lengths.Length ? Mathf.Max(lengths[i], 0.01f) : 1f;
                float t = Mathf.Clamp01(Vector3.Dot(head.position - pivot.position, pivot.forward) / length);
                Vector3 scale = pivot.localScale;
                // Nunca a cero exacto: una matriz degenerada da avisos de normales en el dibujo.
                scale.z = Mathf.Max(t, 0.0001f);
                pivot.localScale = scale;
                total += length;
                filled += length * t;
                last = t;
            }
            Progress = total > 0f ? filled / total : 1f;
            Arrived = last >= 0.999f;
            if (fall != null && fall.activeSelf != Arrived) fall.SetActive(Arrived);
            DriveWheel();
        }

        void DriveWheel()
        {
            if (wheel == null) return;
            if (!Arrived)
            {
                // Viene el agua: la rueda sigue sin ella, a su paso de antes.
                coming = true;
                spinUp = 0f;
                if (wheelSpinner != null && wheelSpinner.enabled) wheelSpinner.enabled = false;
                wheel.Rotate(degreesBefore * Time.deltaTime, Space.Self);
            }
            else if (coming)
            {
                spinUp += Time.deltaTime;
                float k = Mathf.SmoothStep(0f, 1f, spinUp / Mathf.Max(spinUpSeconds, 0.01f));
                wheel.Rotate(Vector3.Lerp(degreesBefore, degreesAfter, k) * Time.deltaTime, Space.Self);
                if (spinUp >= spinUpSeconds)
                {
                    coming = false;
                    if (wheelSpinner != null) wheelSpinner.enabled = true;
                }
            }
        }

        void OnDisable()
        {
            // Si se apaga a medias (cambio de escena, salir de Play) la rueda no se queda sin su Spinner.
            if (wheelSpinner != null) wheelSpinner.enabled = true;
        }
    }
}
