using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Pista de atasco de la palanca del molino (guion §9.7). Si el jugador lleva un rato en el vestíbulo sin avanzar —no
    /// empuja la caja ni se sube a ella ni tira de la palanca—, el pomo se va encendiendo despacio hasta un brillo medio
    /// (<see cref="PalancaResalte.SetResalte"/>). Cualquier avance, salir del vestíbulo o accionar la palanca lo apaga y
    /// reinicia la cuenta. Con movimiento reducido no hay subida ni respiración: se enciende fijo. No cuenta durante
    /// diálogos, lecturas, cinemáticas ni combate.
    /// </summary>
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Lever), typeof(PalancaResalte))]
    public sealed class PalancaPista : MonoBehaviour
    {
        const string Vestibulo = "valdara.molino.vestibulo";

        [SerializeField] RailPushable caja;
        [Tooltip("Segundos de juego sin avanzar antes de empezar a encender el pomo.")]
        [SerializeField, Min(1f)] float segundosDeEspera = 45f;
        [SerializeField, Min(.1f)] float segundosDeSubida = 12f;
        [SerializeField, Range(0f, 1f)] float maximo = .6f;
        [SerializeField, Min(.01f)] float avanceMinimoDeCaja = .05f;

        Lever palanca;
        PalancaResalte resalte;
        CameraDirector director;
        DialogueRunner dialogos;
        CatMotor gato;
        float espera, cajaVista, puesto;
        int etapa = -1;
        bool reducido;

        /// <summary>Segundos acumulados sin avanzar.</summary>
        public float Espera => espera;
        /// <summary>Intensidad que ha puesto esta pista (0 si no ha encendido nada).</summary>
        public float Intensidad => puesto;

        void Awake()
        {
            palanca = GetComponent<Lever>();
            resalte = GetComponent<PalancaResalte>();
        }

        void Start()
        {
            director = FindAnyObjectByType<CameraDirector>();
            dialogos = FindAnyObjectByType<DialogueRunner>();
            gato = FindAnyObjectByType<CatMotor>();
        }

        void Update()
        {
            if (palanca.IsOn)
            {
                Reiniciar();
                enabled = false;
                return;
            }
            if (!director || !caja || !gato) return;
            if (!ValdaraGuide.PendientePalanca || !director.Zone || director.Zone.ZoneId != Vestibulo)
            {
                Reiniciar();
                return;
            }
            if (!Explorando()) return;

            int ahora = !caja.AtEnd ? 0 : RouteProgress.SobreCajaDelMolino(gato.transform.position) ? 2 : 1;
            if (ahora != etapa || Mathf.Abs(caja.Travelled - cajaVista) >= avanceMinimoDeCaja)
            {
                Reiniciar();
                etapa = ahora;
                cajaVista = caja.Travelled;
                return;
            }

            espera += Time.deltaTime;
            if (espera < segundosDeEspera) return;
            bool quieto = ElBosque.Vfx.Vfx.ReducedMotion;
            float objetivo = maximo * (quieto ? 1f : Mathf.Clamp01((espera - segundosDeEspera) / segundosDeSubida));
            // Solo sube: si otra pista ya brilla más, no se toca. Con movimiento reducido recién activado se vuelve a poner.
            if (objetivo > resalte.Intensidad + .002f || (puesto > 0f && quieto != reducido))
            {
                puesto = objetivo;
                reducido = quieto;
                resalte.SetResalte(puesto);
            }
        }

        bool Explorando() =>
            Time.timeScale > 0f && !(dialogos && dialogos.IsRunning) && !director.Reading && director.Target != CameraDirector.Mode.Ins
            && !director.CombatActive && !director.CinematicActive && !Cinematics.Playing && !Cutscene.AnyPlaying;

        void Reiniciar()
        {
            espera = 0f;
            etapa = -1;
            if (puesto <= 0f) return;
            puesto = 0f;
            resalte.SetResalte(0f);
        }
    }
}
