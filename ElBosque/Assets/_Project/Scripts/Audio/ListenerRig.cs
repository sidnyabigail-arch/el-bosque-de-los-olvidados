using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Oyente del juego (§14.4: «cambiar a TER no altera la ubicación de los sonidos: cambia la posición del
    /// oyente»). En ISO la cámara está a unos 40 m del gato: con el AudioListener en ella todo el mundo sonaría
    /// igual de lejos y el gato no estaría en el centro de lo que se oye. Aquí el oyente va en la cabeza del gato,
    /// desplazado hacia la cámara como mucho <see cref="maxCameraOffset"/> metros, y mira hacia donde mira la
    /// cámara, para que izquierda y derecha coincidan con la pantalla:
    /// - ISO: a 2,5 m del gato, hacia la cámara (arriba y atrás).
    /// - TER: la cámara está a 2–4 m detrás: el oyente queda en ella o casi.
    /// - INS: la cámara sale de los ojos: el oyente está en los ojos.
    /// Las fuentes no se mueven al cambiar de cámara: solo el oyente, de forma continua durante la transición.
    /// Mientras está activo apaga los demás AudioListener (el de la cámara) y los devuelve al desactivarse.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    [RequireComponent(typeof(AudioListener))]
    public class ListenerRig : MonoBehaviour
    {
        [SerializeField] Transform cat;
        [Tooltip("Cámara de la que se toma la orientación; vacío = Camera.main.")]
        [SerializeField] Transform cameraTransform;
        [SerializeField] float headHeight = 0.5f;
        [Tooltip("Metros que el oyente se separa del gato hacia la cámara.")]
        [SerializeField] float maxCameraOffset = 2.5f;

        readonly List<AudioListener> silenced = new List<AudioListener>();
        AudioListener own;

        /// <summary>El oyente del gato que está sonando, o null.</summary>
        public static ListenerRig Active { get; private set; }

        /// <summary>Deja un oyente en el gato si la escena no lo tiene.</summary>
        public static ListenerRig Ensure(Transform catTransform)
        {
            ListenerRig rig = FindAnyObjectByType<ListenerRig>();
            if (rig == null)
            {
                var go = new GameObject("Oyente (gato)");
                go.SetActive(false);
                go.AddComponent<AudioListener>();
                rig = go.AddComponent<ListenerRig>();
                rig.cat = catTransform;
                go.SetActive(true);
            }
            else if (rig.cat == null) rig.cat = catTransform;
            return rig;
        }

        void OnEnable()
        {
            own = GetComponent<AudioListener>();
            Active = this;
            Silence();
        }

        void OnDisable()
        {
            foreach (AudioListener listener in silenced)
                if (listener != null) listener.enabled = true;
            silenced.Clear();
            if (Active == this) Active = null;
        }

        /// <summary>Solo puede haber un AudioListener activo: se apagan los demás (normalmente, el de la cámara).</summary>
        void Silence()
        {
            foreach (AudioListener listener in FindObjectsByType<AudioListener>(FindObjectsInactive.Exclude))
            {
                if (listener == own || !listener.enabled) continue;
                listener.enabled = false;
                silenced.Add(listener);
            }
        }

        void LateUpdate()
        {
            if (cat == null)
            {
                // Sin gato no hay a quién seguir: vuelve el oyente de la cámara.
                enabled = false;
                return;
            }
            Transform view = cameraTransform != null ? cameraTransform : Camera.main != null ? Camera.main.transform : null;
            Vector3 head = cat.position + Vector3.up * headHeight;
            if (view == null)
            {
                transform.SetPositionAndRotation(head, cat.rotation);
                return;
            }
            transform.SetPositionAndRotation(head + Vector3.ClampMagnitude(view.position - head, maxCameraOffset), view.rotation);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => Active = null;
    }
}
