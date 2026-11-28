using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Sujeción de una Corteza (C03.01): un tirante de raíz la une a un nudo del suelo. Mientras la sujeta, los zarpazos
    /// rebotan. El pulso de resonancia deja a la vista el tirante y el nudo unos segundos (y enciende la conexión de la
    /// que sale): solo entonces el nudo se puede cortar a zarpazos, y cortado la Corteza se vence como las demás. El pulso
    /// la aturde (<see cref="Corteza.Resonate"/>), pero no la vence por sí solo.
    /// Si el encuentro se reinicia (derrota, o el gato se aleja), la Corteza recupera la sujeción.
    /// </summary>
    public class CortezaTether : MonoBehaviour, IResonant
    {
        const int Segments = 9;

        [SerializeField] Corteza corteza;
        [Tooltip("Nudo del suelo: su salud recibe los zarpazos mientras está a la vista.")]
        [SerializeField] Health knot;
        [Tooltip("Dibujo del nudo: se hunde al cortarlo.")]
        [SerializeField] Transform knotVisual;
        [Tooltip("Se enciende mientras el nudo se puede cortar.")]
        [SerializeField] GameObject knotGlow;
        [SerializeField] LineRenderer tether;
        [Tooltip("Conexión de la que sale la raíz: el pulso la enciende también.")]
        [SerializeField] ResonantConnection connection;
        [Tooltip("Lo que deja al vencerla: si cae fuera de alcance (contra una orilla), se acerca al interior del encuentro.")]
        [SerializeField] Transform drop;
        [SerializeField] BoxCollider dropArea;
        [SerializeField] float dropMargin = 0.9f;

        [Header("Tiempos")]
        [Tooltip("Segundos a la vista tras un pulso.")]
        [SerializeField] float revealSeconds = 5f;
        [Tooltip("Parpadeo del tirante cuando rebota un golpe: deja ver de dónde viene la sujeción.")]
        [SerializeField] float flickerSeconds = 0.3f;

        [Header("Avisos")]
        [Tooltip("Evento que se consume con el primer golpe que rebota (muestra la ayuda de la campanilla).")]
        [SerializeField] string deflectId;
        [SerializeField] string deflectMessage = "El golpe rebota: algo la sostiene";
        [SerializeField] string revealMessage = "Ahí está lo que la sostiene: corta el nudo mientras se ve";
        [Tooltip("Evento que se consume al cortar el nudo (retira la ayuda).")]
        [SerializeField] string cutId;
        [SerializeField] string cutMessage = "La raíz se suelta: la Corteza ya no tiene sujeción";

        readonly Vector3[] points = new Vector3[Segments];
        Vector3 knotScale = Vector3.one;
        float revealedUntil = -1f;
        float flickerUntil = -1f;
        float lastDeflect = -10f;
        bool revealExplained;
        bool cut;
        bool dropPlaced;

        /// <summary>La raíz sigue sujetando a la Corteza: los golpes rebotan.</summary>
        public bool Holding => !cut && !corteza.IsDisarmed;
        /// <summary>La Corteza está fuera de su raíz y peleando: antes, o al volver a su sitio, no hay nada que revelar.</summary>
        public bool Fighting => !corteza.Emerging && corteza.Current != Corteza.State.Dormant && corteza.Current != Corteza.State.Returning
            && corteza.Current != Corteza.State.Disarmed;
        /// <summary>El nudo está a la vista y se puede cortar.</summary>
        public bool Revealed => Holding && Fighting && Time.time < revealedUntil;

        void Awake()
        {
            if (knotVisual != null) knotScale = knotVisual.localScale;
            if (knotGlow != null) knotGlow.SetActive(false);
            tether.positionCount = Segments;
            tether.enabled = false;
            corteza.Health.Invulnerable = DeflectsBody;
            knot.Invulnerable = DeflectsKnot;
            knot.Damaged += OnKnotHit;
            knot.Died += Cut;
        }

        void OnEnable() => Resonants.Register(this);

        void OnDisable() => Resonants.Unregister(this);

        void Update()
        {
            // Encuentro ya ganado (o partida cargada después): el nudo queda cortado.
            if (corteza.IsDisarmed) PlaceDrop();
            if (corteza.IsDisarmed && !cut) ShowCut();
            // Reinicio (derrota, o el gato se alejó): la Corteza está en su sitio con la salud entera; el nudo, también.
            else if (corteza.Current == Corteza.State.Dormant && corteza.Health.Current == corteza.Health.Max && (cut || knot.Current < knot.Max || revealedUntil > 0f))
                Restore();

            bool revealed = Revealed;
            if (knotGlow != null && knotGlow.activeSelf != revealed) knotGlow.SetActive(revealed);
            tether.enabled = Holding && (revealed || Time.time < flickerUntil);
            if (tether.enabled) Draw();
        }

        public float ResonanceDistance(Vector3 origin)
        {
            if (!Holding || !Fighting) return float.PositiveInfinity;
            Vector3 a = KnotPoint, ab = BodyPoint - a;
            float t = Mathf.Clamp01(Vector3.Dot(origin - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
            return Vector3.Distance(origin, a + ab * t);
        }

        /// <summary>El pulso enseña de qué está sujeta; aturdirla es cosa de la Corteza, si está a su alcance.</summary>
        public void Resonate(ResonancePulse pulse)
        {
            if (!Holding || !Fighting) return;
            revealedUntil = Time.time + revealSeconds;
            if (connection != null) connection.Resonate(pulse);
            else GameAudio.PlayAt(SoundKeys.BellAnswer, KnotPoint, SoundKeys.AnswerDelay);
            if (revealExplained) return;
            revealExplained = true;
            Messages.Show(revealMessage);
        }

        Vector3 KnotPoint => knot.transform.position + Vector3.up * 0.15f;
        Vector3 BodyPoint => corteza.transform.position + Vector3.up * 0.4f;

        bool DeflectsBody()
        {
            if (!Holding) return false;
            Deflected(BodyPoint);
            return true;
        }

        bool DeflectsKnot()
        {
            // Fuera del combate es un tocón más: ni se corta ni avisa.
            if (!Holding || !Fighting) return true;
            if (Revealed) return false;
            Deflected(KnotPoint);
            return true;
        }

        void Deflected(Vector3 at)
        {
            if (Time.time - lastDeflect < 0.2f) return;
            lastDeflect = Time.time;
            flickerUntil = Time.time + flickerSeconds;
            GameAudio.PlayAt(SoundKeys.HitDeflected, at);
            if (string.IsNullOrEmpty(deflectId) || GameState.TryConsume(deflectId)) Messages.Show(deflectMessage);
        }

        void OnKnotHit(Hit hit) => GameAudio.PlayAt(SoundKeys.HitLands, KnotPoint);

        void Cut()
        {
            ShowCut();
            GameAudio.PlayAt(SoundKeys.ObjectBreak, KnotPoint);
            // Al perder la raíz se tambalea, como con un pulso.
            corteza.Resonate(null);
            Messages.Show(cutMessage);
            if (!string.IsNullOrEmpty(cutId)) GameState.TryConsume(cutId);
        }

        void ShowCut()
        {
            cut = true;
            revealedUntil = -1f;
            if (knotVisual != null) knotVisual.localScale = new Vector3(knotScale.x, knotScale.y * 0.3f, knotScale.z);
        }

        /// <summary>El fragmento queda dentro del volumen del encuentro, donde el gato llega siempre.</summary>
        void PlaceDrop()
        {
            if (dropPlaced || drop == null || dropArea == null) return;
            dropPlaced = true;
            Transform area = dropArea.transform;
            Vector3 local = area.InverseTransformPoint(drop.position) - dropArea.center;
            Vector3 half = dropArea.size * 0.5f - Vector3.one * dropMargin;
            local.x = Mathf.Clamp(local.x, -half.x, half.x);
            local.z = Mathf.Clamp(local.z, -half.z, half.z);
            drop.position = area.TransformPoint(local + dropArea.center);
        }

        void Restore()
        {
            cut = false;
            revealedUntil = -1f;
            knot.Restore();
            if (knotVisual != null) knotVisual.localScale = knotScale;
        }

        /// <summary>Raíz tendida entre el nudo y el cuerpo: ondea despacio y se pega al suelo en medio.</summary>
        void Draw()
        {
            Vector3 a = KnotPoint, b = BodyPoint;
            Vector3 side = Vector3.Cross(Vector3.up, b - a).normalized;
            float strength = Mathf.Min(0.16f, Vector3.Distance(a, b) * 0.08f);
            for (int i = 0; i < Segments; i++)
            {
                float t = i / (Segments - 1f);
                float belly = Mathf.Sin(t * Mathf.PI);
                points[i] = Vector3.Lerp(a, b, t)
                    + side * (belly * strength * Mathf.Sin(i * 1.9f + Time.time * 3f))
                    + Vector3.down * (belly * Mathf.Min(a.y, b.y) * 0.1f);
            }
            tether.SetPositions(points);
        }
    }
}
