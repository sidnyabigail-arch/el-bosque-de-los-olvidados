using ElBosque.Combat;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Sonidos de una Corteza sin tocar su script: sale del mojón, anuncia el ataque (la señal de §14.3 también se oye),
    /// golpea, queda aturdida por el pulso, recibe un zarpazo, se desarma y sus restos se hunden. Mira
    /// <see cref="Corteza.Current"/>, <see cref="Corteza.CurrentPattern"/>, <see cref="Corteza.Emerging"/> y
    /// <see cref="Corteza.Sinking"/> como un observador y escucha su <see cref="Health"/>.
    /// Lo añade el servicio a cada Corteza al cargar la escena (también a las que aún están apagadas).
    /// - Lo que ya estaba así al encenderse (una Corteza vencida en una partida cargada) se toma como punto de partida:
    ///   no suena nada al cargar.
    /// - Salir del mojón: el cuerpo pasa de oculto (sin colisión) a visible mientras aún está saliendo.
    /// - Raíces: crujido del aviso y, cuando clava los brazos, la tierra que retumba en la franja; el brote suena en medio
    ///   de la franja. Barrido: el mismo aviso y el golpe donde pasan las garras.
    /// - Las claves propias que aún no tienen archivo (<see cref="SoundKeys.CortezaRoots"/>, <see cref="SoundKeys.CortezaSweep"/>,
    ///   <see cref="SoundKeys.CortezaSealOff"/>, <see cref="SoundKeys.CortezaSink"/>) suenan en cuanto el banco las tenga;
    ///   mientras, suena la de siempre que más se parece.
    /// </summary>
    [RequireComponent(typeof(Corteza))]
    public class CortezaSounds : MonoBehaviour
    {
        Corteza corteza;
        CharacterController controller;
        Health health;
        Corteza.State last;
        bool wasHidden;
        bool wasSinking;
        bool started;

        Vector3 Body => transform.position + Vector3.up * 0.6f;
        /// <summary>Medio de la franja de las raíces (1,6 m por delante).</summary>
        Vector3 RootsZone => transform.position + transform.forward * 0.9f;

        void Awake()
        {
            corteza = GetComponent<Corteza>();
            controller = GetComponent<CharacterController>();
            health = corteza.Health;
        }

        void OnEnable()
        {
            started = false;
            if (health == null) return;
            health.Damaged += OnHurt;
            health.Died += OnDisarmed;
        }

        void OnDisable()
        {
            if (health == null) return;
            health.Damaged -= OnHurt;
            health.Died -= OnDisarmed;
        }

        void Update()
        {
            Corteza.State state = corteza.Current;
            bool hidden = corteza.Emerging && controller != null && !controller.enabled;
            bool sinking = corteza.Sinking;
            if (!started)
            {
                started = true;
                last = state;
                wasHidden = hidden;
                wasSinking = sinking;
                return;
            }
            if (wasHidden && !hidden && corteza.Emerging) GameAudio.PlayAt(SoundKeys.CortezaEmerge, transform.position);
            wasHidden = hidden;
            if (sinking && !wasSinking) PlayOwn(SoundKeys.CortezaSink, SoundKeys.CortezaEmerge, transform.position, 0f, 0.6f);
            wasSinking = sinking;
            if (state == last) return;
            last = state;
            bool sweep = corteza.CurrentPattern == Corteza.Pattern.Sweep;
            switch (state)
            {
                case Corteza.State.Windup:
                    GameAudio.PlayAt(SoundKeys.CortezaWindup, Body);
                    // Clava los brazos hacia el 40 % del aviso: retumba la tierra donde van a salir.
                    if (!sweep) GameAudio.PlayAt(SoundKeys.CortezaEmerge, RootsZone, corteza.WindupDuration * 0.38f, 0.5f);
                    break;
                case Corteza.State.Strike:
                    if (sweep) PlayOwn(SoundKeys.CortezaSweep, SoundKeys.CortezaStrike, transform.position + transform.forward * 0.8f, 0f, 1f);
                    else PlayOwn(SoundKeys.CortezaRoots, SoundKeys.CortezaStrike, RootsZone, 0f, 1f);
                    break;
                case Corteza.State.Stunned: GameAudio.PlayAt(SoundKeys.CortezaStunned, Body); break;
            }
        }

        void OnHurt(Hit hit) => GameAudio.PlayAt(SoundKeys.CortezaHurt, Body);

        // Solo al vencerla en juego: ForceDisarmed (partida cargada) no avisa por Died. Cae; el sello se apaga; y cuando las
        // piezas se desprenden una a una (Desarmada, desde ~1,5 s), astillas.
        void OnDisarmed()
        {
            GameAudio.PlayAt(SoundKeys.CortezaFall, transform.position + Vector3.up * 0.3f, 0.1f);
            PlayOwn(SoundKeys.CortezaSealOff, SoundKeys.CortezaStunned, Body, 0.15f, 0.6f);
            GameAudio.PlayAt(SoundKeys.ObjectBreak, transform.position + Vector3.up * 0.2f, 1.55f, 0.7f);
        }

        /// <summary>La clave propia si el banco ya tiene su archivo; si no, la de reserva.</summary>
        static void PlayOwn(string key, string fallback, Vector3 position, float delay, float volume)
        {
            SoundBank bank = AudioService.Instance != null ? AudioService.Instance.Bank : null;
            SoundBank.Entry entry = bank != null ? bank.Find(key) : null;
            bool has = entry != null && entry.clips != null && entry.clips.Length > 0 && entry.clips[0] != null;
            GameAudio.PlayAt(has ? key : fallback, position, delay, volume);
        }
    }
}
