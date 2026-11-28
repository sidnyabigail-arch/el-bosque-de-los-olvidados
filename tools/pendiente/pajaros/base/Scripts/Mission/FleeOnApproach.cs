using ElBosque.Audio;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Animalillo que espanta el gato: al acercarse sale volando (o corriendo) en dirección contraria, sube,
    /// se encoge y desaparece. Vuelve a su sitio cuando el gato se ha alejado un rato.
    /// </summary>
    public class FleeOnApproach : MonoBehaviour
    {
        [SerializeField] float radius = 3.2f;
        [SerializeField] float speed = 5f;
        [Tooltip("Cuánto sube por cada metro que se aleja; 0 para los que huyen por el suelo.")]
        [SerializeField] float climb = 0.9f;
        [SerializeField] float seconds = 2.6f;
        [SerializeField] float returnAfter = 25f;
        [Tooltip("Pose de vuelo: se enciende al huir y se apaga la de reposo.")]
        [SerializeField] GameObject resting;
        [SerializeField] GameObject flying;

        Transform cat;
        Vector3 home, direction, scale;
        float fleeing = -1f, away;

        void Start()
        {
            var motor = FindAnyObjectByType<CatMotor>();
            if (motor != null) cat = motor.transform;
            home = transform.position;
            scale = transform.localScale;
            Pose(false);
        }

        void Update()
        {
            if (cat == null) return;
            if (fleeing < 0f)
            {
                Vector3 offset = home - cat.position;
                offset.y = 0f;
                if (!gameObject.activeSelf || offset.sqrMagnitude > radius * radius) return;
                direction = (offset.sqrMagnitude > 0.01f ? offset.normalized : transform.forward) + Vector3.up * climb;
                transform.rotation = Quaternion.LookRotation(new Vector3(direction.x, 0f, direction.z));
                fleeing = 0f;
                Pose(true);
                if (climb > 0f) GameAudio.PlayAt(SoundKeys.BirdsFlee, transform.position);
                return;
            }

            fleeing += Time.deltaTime;
            if (fleeing < seconds)
            {
                transform.position += direction * (speed * Time.deltaTime);
                // Aleteo: el cuerpo se estira y se encoge; al final se pierde de vista.
                float flap = 1f + 0.18f * Mathf.Sin(fleeing * 32f);
                float shrink = Mathf.Clamp01((seconds - fleeing) / 0.6f);
                transform.localScale = new Vector3(scale.x * flap, scale.y, scale.z) * shrink;
                return;
            }
            transform.localScale = Vector3.zero;
            away += Time.deltaTime;
            Vector3 gap = home - cat.position;
            gap.y = 0f;
            if (away < returnAfter || gap.sqrMagnitude < radius * radius * 9f) return;
            transform.position = home;
            transform.localScale = scale;
            fleeing = -1f;
            away = 0f;
            Pose(false);
        }

        void Pose(bool inFlight)
        {
            if (resting != null) resting.SetActive(!inFlight);
            if (flying != null) flying.SetActive(inFlight);
        }
    }
}
