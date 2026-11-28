using System.Collections;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Respuesta física de los mecanismos del molino (C03.02–C03.04). La caja se tambalea y la cámara da un golpe leve al
    /// llegar a su tope; la palanca hace dar una vuelta rápida al engranaje; cada componente que entra en el soporte lo
    /// hace destellar y, con los tres, vibra, se encienden los símbolos y queda registrado el hito «soporte armado».
    /// Los sonidos de empujar, accionar, reparar y colocar ya los pone <see cref="CatSounds"/>.
    /// </summary>
    public class MechanismFeedback : MonoBehaviour
    {
        [SerializeField] CameraDirector director;

        [Header("Caja")]
        [SerializeField] RailPushable crate;
        [Tooltip("Lo que se tambalea; sin él, nada.")]
        [SerializeField] Transform crateVisual;

        [Header("Palanca")]
        [SerializeField] Lever lever;
        [SerializeField] Transform gear;
        [SerializeField] Vector3 gearAxis = Vector3.forward;
        [SerializeField] float gearBurstDegrees = 540f;
        [SerializeField] float gearBurstSeconds = 1.1f;

        [Header("Soporte")]
        [SerializeField] RepairSpot[] components = new RepairSpot[0];
        [SerializeField] SymbolLock symbols;
        [SerializeField] Light supportLight;
        [SerializeField] float flashIntensity = 3.2f;
        [SerializeField] float flashSeconds = 0.7f;
        [Tooltip("Encendido mientras se pueden girar los símbolos.")]
        [SerializeField] GameObject readyGlow;
        [Tooltip("Evento que se consume con los tres componentes puestos.")]
        [SerializeField] string armedId;
        [SerializeField] string armedMessage = "El soporte vibra: los símbolos ya giran";

        bool crateAtEnd;
        float burst;
        float flash;
        float restingIntensity;

        /// <summary>Los tres componentes están puestos.</summary>
        public bool Armed
        {
            get
            {
                foreach (RepairSpot spot in components)
                    if (!spot.IsRepaired) return false;
                return components.Length > 0;
            }
        }

        void Start()
        {
            crateAtEnd = crate != null && crate.AtEnd;
            if (supportLight != null) restingIntensity = supportLight.intensity;
            if (lever != null) lever.Activated.AddListener(OnLever);
            foreach (RepairSpot spot in components) spot.Repaired.AddListener(OnComponent);
        }

        void OnDestroy()
        {
            if (lever != null) lever.Activated.RemoveListener(OnLever);
            foreach (RepairSpot spot in components)
                if (spot != null) spot.Repaired.RemoveListener(OnComponent);
        }

        void Update()
        {
            if (crate != null && crate.AtEnd != crateAtEnd)
            {
                crateAtEnd = crate.AtEnd;
                // Al cargar, la caja vuelve a su sitio guardado en su propio Start: eso no es un golpe contra el tope.
                if (crateAtEnd && Time.timeSinceLevelLoad > 1f)
                {
                    director.Shake(0.05f, 0.18f);
                    if (crateVisual != null) StartCoroutine(Wobble());
                }
            }
            if (burst > 0f)
            {
                float dt = Mathf.Min(burst, Time.deltaTime);
                burst -= dt;
                // Arranca deprisa y se frena: el doble de velocidad al principio que de media.
                if (gear != null) gear.Rotate(gearAxis * (gearBurstDegrees / gearBurstSeconds * 2f * (burst / gearBurstSeconds) * dt), Space.Self);
            }
            if (flash > 0f)
            {
                flash = Mathf.Max(0f, flash - Time.deltaTime / Mathf.Max(0.05f, flashSeconds));
                if (supportLight != null) supportLight.intensity = Mathf.Lerp(restingIntensity, flashIntensity, flash);
            }
            if (readyGlow != null)
            {
                bool ready = Armed && !symbols.IsSolved;
                if (readyGlow.activeSelf != ready) readyGlow.SetActive(ready);
            }
        }

        void OnLever()
        {
            // Al cargar una partida con la palanca ya accionada, Lever repite su aviso: eso no se celebra.
            if (Time.timeSinceLevelLoad < 1f) return;
            burst = gearBurstSeconds;
            director.Shake(0.07f, 0.25f);
        }

        void OnComponent()
        {
            flash = 1f;
            if (!Armed || string.IsNullOrEmpty(armedId) || !GameState.TryConsume(armedId)) return;
            GameAudio.PlayAt(SoundKeys.SupportArmed, transform.position, 0.45f);
            Messages.Show(armedMessage);
        }

        IEnumerator Wobble()
        {
            Quaternion rest = crateVisual.localRotation;
            const float seconds = 0.45f;
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                float fade = 1f - t / seconds;
                crateVisual.localRotation = rest * Quaternion.Euler(0f, 0f, -5f * fade * Mathf.Sin(t * 26f));
                yield return null;
            }
            crateVisual.localRotation = rest;
        }
    }
}
