using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Recorridos cortos por los patios. Los puestos del relato prevalecen sobre el paseo.</summary>
    public class VillageRoutine : MonoBehaviour
    {
        public enum Resident { Brumo, Mora, Elio }

        [SerializeField] Resident resident;
        [SerializeField] Vector3[] path;
        [SerializeField] int storyStop;
        [SerializeField] float workYaw;
        [SerializeField] float storyYaw;
        [SerializeField] PlayerInputReader player;
        [Tooltip("Ventana/farol del hogar. Se enciende al llegar por la noche y se apaga después.")]
        [SerializeField] Light nightWindow;

        NpcAnimator npc;
        int stop;
        int lastGoal = -1;
        bool visiting;
        bool initialized;
        float wait;
        bool surveyed;
        bool nightAtHome;
        float nightHomeSeconds;
        Talker[] talkers;
        Transform visual;

        public bool CallingBrumo => resident == Resident.Brumo && !GameState.HasFlag("brumo_conocido")
            && Vector3.Distance(transform.position, path[storyStop]) > 0.6f;

        void Awake()
        {
            npc = GetComponent<NpcAnimator>();
            visual = transform.Find("Visual");
            talkers = GetComponentsInChildren<Talker>(true);
            if (nightWindow != null) nightWindow.enabled = false;
        }

        // La cinta trae el anochecer antes de que el gato elija el ramal. Brumo aún
        // atiende en el porche durante esa visita y al cargar una partida de esa tarde.
        bool GoesHomeAtNight => resident != Resident.Brumo || !GameState.HasFlag("prueba_cinta_preservada")
            || GameState.HasFlag(NightSequence.WakeFlag);

        int DayDestination()
        {
            bool dawn = GameState.HasFlag("amanecer");
            if (resident == Resident.Elio)
                return GameState.HasFlag("brumo_conocido") ? storyStop : visiting ? 0 : 1;
            if (resident == Resident.Brumo)
            {
                bool receiving = GameState.Reached("llegada_plaza") || GameState.Reached("pip_guia_cabana")
                    || GameState.Reached("brumo_va_porche") || GameState.Reached("brumo_conocido");
                if (dawn ? !GameState.HasFlag("brumo_mapa") : receiving && !GameState.HasFlag("prueba_cinta_preservada"))
                    return storyStop;
            }
            else if (dawn || (GameState.HasFlag("prueba_cinta_preservada") && !AnchorNetwork.HasChoice))
                return storyStop;
            return visiting ? 0 : 1;
        }

        void Update()
        {
            if (path == null || path.Length < 2 || player == null || Time.deltaTime <= 0f) return;
            bool night = GameState.HasFlag("noche") && !GameState.HasFlag("amanecer");
            bool retiring = night && GoesHomeAtNight;
            if (!retiring && nightAtHome)
            {
                nightAtHome = false;
                nightHomeSeconds = 0f;
                if (nightWindow != null) nightWindow.enabled = false;
                if (visual != null) visual.gameObject.SetActive(true);
                SetTalkers(true);
            }
            int goal = night ? (retiring ? path.Length - 1 : storyStop) : DayDestination();
            if (!initialized)
            {
                stop = goal;
                transform.position = path[stop];
                initialized = true;
            }

            // Durante los diálogos/cortos la puesta en escena posee los giros y los gestos.
            if (Cutscene.AnyPlaying || Cinematics.Playing || !player.IsGameplay) return;

            if (lastGoal != goal)
            {
                lastGoal = goal;
                wait = 0f;
                surveyed = false;
            }
            Vector3 toCat = player.transform.position - transform.position;
            if (stop != goal || (transform.position - path[goal]).sqrMagnitude > 0.001f)
            {
                int next = stop == goal ? goal : stop + System.Math.Sign(goal - stop);
                Vector3 direction = path[next] - transform.position;
                // Deja hablar y no empuja al jugador si está delante.
                if (toCat.sqrMagnitude < 1.2f && Vector3.Dot(toCat, direction) > 0f) return;
                npc.IdleClip = "Reposo";
                if (direction.sqrMagnitude > 0.0001f) Face(Quaternion.LookRotation(direction));
                transform.position = Vector3.MoveTowards(transform.position, path[next], npc.LimitSpeed(1.1f) * Time.deltaTime);
                if (transform.position == path[next]) stop = next;
                return;
            }

            if (retiring)
            {
                if (!nightAtHome)
                {
                    nightAtHome = true;
                    nightHomeSeconds = 0f;
                    SetTalkers(false);
                    if (visual != null) visual.gameObject.SetActive(false);
                }
                nightHomeSeconds += Time.deltaTime;
                if (nightWindow != null) nightWindow.enabled = nightHomeSeconds < 5f;
                npc.IdleClip = "Reposo";
                return;
            }

            bool atBench = resident == Resident.Brumo && goal == 1;
            npc.IdleClip = atBench ? "Martillar" : "Reposo";
            float yaw = goal == storyStop ? storyYaw : goal == 1 ? workYaw : workYaw + 105f;
            // En el extremo de su ronda observa la plaza y señala la ruta desde el mapa.
            if (resident == Resident.Mora && visiting && goal == 0 && !surveyed && wait >= 1.2f)
            {
                npc.Play("Senalar");
                surveyed = true;
            }
            Face(Quaternion.Euler(0f, yaw, 0f));
            if (toCat.sqrMagnitude < 1.5f || (goal != 0 && goal != 1)) return;
            wait += Time.deltaTime;
            if (wait < (visiting ? 5f : 12f)) return;
            wait = 0f;
            visiting = !visiting;
        }

        void SetTalkers(bool enabled)
        {
            if (talkers == null) return;
            foreach (Talker talker in talkers) talker.enabled = enabled;
        }

        void Face(Quaternion rotation) =>
            transform.rotation = Quaternion.RotateTowards(transform.rotation, rotation, 200f * Time.deltaTime);
    }
}
