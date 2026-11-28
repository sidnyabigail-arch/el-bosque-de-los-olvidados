using ElBosque.Combat;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Sonidos de una Corteza sin tocar su script: sale del mojón, anuncia el golpe (la señal de §14.3 también se
    /// oye), golpea, queda aturdida por el pulso, recibe un zarpazo y se desarma. Mira <see cref="Corteza.Current"/>
    /// y <see cref="Corteza.Emerging"/> como un observador y escucha su <see cref="Health"/>.
    /// Lo añade el servicio a cada Corteza al cargar la escena (también a las que aún están apagadas).
    /// - Lo que ya estaba así al encenderse (una Corteza vencida en una partida cargada) se toma como punto de partida:
    ///   no suena nada al cargar.
    /// - Salir del mojón: el cuerpo pasa de oculto (sin colisión) a visible mientras aún está saliendo.
    /// </summary>
    [RequireComponent(typeof(Corteza))]
    public class CortezaSounds : MonoBehaviour
    {
        Corteza corteza;
        CharacterController controller;
        Health health;
        Corteza.State last;
        bool wasHidden;
        bool started;

        Vector3 Body => transform.position + Vector3.up * 0.6f;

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
            if (!started)
            {
                started = true;
                last = state;
                wasHidden = hidden;
                return;
            }
            if (wasHidden && !hidden && corteza.Emerging) GameAudio.PlayAt(SoundKeys.CortezaEmerge, transform.position);
            wasHidden = hidden;
            if (state == last) return;
            last = state;
            switch (state)
            {
                case Corteza.State.Windup: GameAudio.PlayAt(SoundKeys.CortezaWindup, Body); break;
                case Corteza.State.Strike: GameAudio.PlayAt(SoundKeys.CortezaStrike, transform.position + transform.forward * 0.8f); break;
                case Corteza.State.Stunned: GameAudio.PlayAt(SoundKeys.CortezaStunned, Body); break;
            }
        }

        void OnHurt(Hit hit) => GameAudio.PlayAt(SoundKeys.CortezaHurt, Body);

        // Solo al vencerla en juego: ForceDisarmed (partida cargada) no avisa por Died.
        void OnDisarmed() => GameAudio.PlayAt(SoundKeys.CortezaFall, transform.position + Vector3.up * 0.3f, 0.1f);
    }
}
