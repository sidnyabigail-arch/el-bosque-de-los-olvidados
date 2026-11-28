using System;
using System.Collections;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Activa un encuentro solo cuando puede empezar (§11.7): al entrar el gato en su volumen, las
    /// Cortezas quedan preparadas sin hacer daño; si hay una inspección se cierra; se espera a que
    /// la cámara esté en ISO y estable (camera_safe) y solo entonces se entra en contexto de combate.
    /// Si el gato cae, se reintenta desde el punto de control con todo restaurado (§12.4): se le ve caer, la vista se funde a
    /// negro, en negro se recoloca y se restaura todo y vuelve la imagen (tiempos en <see cref="CatMoves.Defeat"/>). No es una
    /// resurrección dentro del argumento: el juego vuelve a un estado anterior coherente.
    /// Si se aleja del volumen más que el margen de salida, el encuentro se suspende: vuelven la
    /// cámara y la exploración, y las Cortezas regresan a su sitio hasta que vuelva a entrar.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public class EncounterController : MonoBehaviour
    {
        public enum State { Idle, Preparing, Active, Completed, Retrying }

        [SerializeField] string persistentId;
        [Tooltip("Solo puede empezar con esta marca de GameState. Vacío = siempre.")]
        [SerializeField] string requiredFlag;
        [SerializeField] Corteza[] enemies;
        [SerializeField] CameraDirector director;
        [SerializeField] PlayerInputReader input;
        [SerializeField] CatMotor player;
        [SerializeField] Health playerHealth;
        [SerializeField] CatCombat playerCombat;
        [Tooltip("Punto seguro para reintentar tras una derrota.")]
        [SerializeField] Transform checkpoint;
        [Tooltip("Metros fuera del volumen a partir de los que el encuentro se suspende (margen de salida, como en §11.8).")]
        [SerializeField] float leashMargin = 3f;
        [Tooltip("Segundos que la cámara sigue en ISO tras vencer, para ver el golpe final y cómo se desarma la defensa.")]
        [SerializeField] float cameraHoldAfterWin = 1.0f;

        BoxCollider volume;
        State state;
        bool holdingCamera;

        public State Current => state;
        /// <summary>Momento en que el combate se habilitó por última vez.</summary>
        public float ActivatedAt { get; private set; } = -1f;
        public int Retries { get; private set; }
        public string PersistentId => persistentId;
        /// <summary>Se avisa en el mismo fotograma en que el encuentro termina.</summary>
        public event Action Completed;

        void Awake()
        {
            volume = GetComponent<BoxCollider>();
            volume.isTrigger = true;
            playerHealth.Died += OnPlayerDefeated;
            if (GameState.IsConsumed(persistentId)) state = State.Completed;
        }

        void Start()
        {
            if (state != State.Completed) return;
            foreach (Corteza enemy in enemies) enemy.ForceDisarmed();
        }

        void Update()
        {
            switch (state)
            {
                case State.Idle:
                    bool armed = string.IsNullOrEmpty(requiredFlag) || GameState.HasFlag(requiredFlag);
                    if (armed && Contains(player.transform.position)) Prepare();
                    break;
                case State.Preparing:
                    if (!Contains(player.transform.position, leashMargin)) Disengage();
                    else if (director.Target == CameraDirector.Mode.Iso && director.IsCameraSafe) Activate();
                    break;
                case State.Active:
                    if (AllDisarmed()) Complete();
                    else if (!Contains(player.transform.position, leashMargin)) Disengage();
                    break;
            }
        }

        void Prepare()
        {
            state = State.Preparing;
            director.CombatActive = true;
            director.CloseInspection();
            foreach (Corteza enemy in enemies) enemy.Prepare(player.transform);
        }

        void Activate()
        {
            state = State.Active;
            ActivatedAt = Time.time;
            input.SetContext(InputContext.Combat);
            foreach (Corteza enemy in enemies) enemy.Activate();
        }

        void Complete()
        {
            state = State.Completed;
            GameState.TryConsume(persistentId);
            input.SetContext(InputContext.Exploration);
            Completed?.Invoke();
            // La cámara no se va a TER en mitad de la parada del golpe final: se queda un momento en ISO.
            if (cameraHoldAfterWin > 0f && isActiveAndEnabled) StartCoroutine(ReleaseCamera());
            else director.CombatActive = false;
        }

        IEnumerator ReleaseCamera()
        {
            holdingCamera = true;
            yield return Seconds(cameraHoldAfterWin);
            holdingCamera = false;
            director.CombatActive = false;
        }

        /// <summary>
        /// El gato se ha ido sin terminar: no se le persigue por todo el mapa ni se deja la cámara
        /// bloqueada en ISO. Al volver a entrar, el encuentro se prepara de nuevo.
        /// </summary>
        void Disengage()
        {
            state = State.Idle;
            director.CombatActive = false;
            if (input.Context == InputContext.Combat) input.SetContext(InputContext.Exploration);
            foreach (Corteza enemy in enemies) enemy.ReturnHome();
        }

        void OnPlayerDefeated()
        {
            if (state != State.Active) return;
            state = State.Retrying;
            StartCoroutine(Retry());
        }

        /// <summary>
        /// Derrota jugable, no una muerte del argumento: el gato cae, la vista se funde a negro y, en negro, se vuelve al punto
        /// seguro con todo restaurado. Cuenta con el tiempo del juego: la pausa también lo detiene.
        /// </summary>
        IEnumerator Retry()
        {
            CombatLog.Add("derrota: el gato cae");
            player.Lock(this);
            // Las defensas dejan de atacar a un gato caído y vuelven a su sitio.
            foreach (Corteza enemy in enemies) enemy.ReturnHome();
            yield return Seconds(CatMoves.Defeat.FadeOutAt);
            yield return Fade(0f, 1f, CatMoves.Defeat.FadeOutSeconds);

            Retries++;
            playerCombat.Cancel();
            player.Teleport(checkpoint.position, checkpoint.rotation);
            playerHealth.Restore();
            foreach (Corteza enemy in enemies) enemy.ResetToStart();
            input.SetContext(InputContext.Exploration);
            director.CombatActive = false;
            CombatLog.Add($"reintento {Retries}: en el punto de control con todo restaurado");
            yield return Seconds(CatMoves.Defeat.HoldBlack);

            player.Unlock(this);
            state = State.Idle;
            yield return Fade(1f, 0f, CatMoves.Defeat.FadeInSeconds);
        }

        static IEnumerator Seconds(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
        }

        IEnumerator Fade(float from, float to, float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                director.OverlayFade = Mathf.Lerp(from, to, Mathf.SmoothStep(0f, 1f, t / seconds));
                yield return null;
            }
            director.OverlayFade = to;
        }

        void OnDisable()
        {
            if (holdingCamera && director != null) director.CombatActive = false;
            holdingCamera = false;
            // Una derrota a medias no deja la vista en negro ni al gato tomado.
            if (state != State.Retrying) return;
            if (director != null) director.OverlayFade = 0f;
            if (player != null) player.Unlock(this);
            if (playerHealth != null && !playerHealth.IsAlive) playerHealth.Restore();
            if (playerCombat != null) playerCombat.Cancel();
            state = State.Idle;
        }

        bool AllDisarmed()
        {
            foreach (Corteza enemy in enemies)
            {
                if (!enemy.IsDisarmed) return false;
            }
            return true;
        }

        bool Contains(Vector3 point, float margin = 0f)
        {
            Vector3 local = transform.InverseTransformPoint(point + Vector3.up * 0.4f) - volume.center;
            Vector3 half = volume.size * 0.5f + Vector3.one * margin;
            return Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z;
        }
    }
}
